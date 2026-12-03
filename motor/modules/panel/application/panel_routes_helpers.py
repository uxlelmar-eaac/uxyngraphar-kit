"""API del panel: una función por ruta, agrupadas por área (catálogo, proyecto, proyectos, flujos guardados,
herramienta). Cada función recibe los datos del pedido (query o JSON) y devuelve lo que va en «ok»."""
from __future__ import annotations
import threading
import time
from pathlib import Path
from typing import Any
import casa
import catalogo
import flujos_guardados as guardados
import generador
import generar
import herramienta
import proyectos
import publicacion
import remoto
import repo
import transaccion
ERRORES_USUARIO = (ValueError, FileNotFoundError, FileExistsError, PermissionError,
                   remoto.SinServidor, remoto.NoEncontrado)   # remoto.SesionRechazada es un PermissionError
ERRORES_CONFLICTO = (transaccion.ProyectoOcupado,)
AUDITADAS = {"/api/repo/instalar": "instalar", "/api/sistemas/traer": "traer del servidor", "/api/repo/actualizar": "actualizar", "/api/repo/quitar": "quitar",
             "/api/repo/desinstalar": "retirar", "/api/repo/flujo": "flujo",
             "/api/repo/flujo/presets/guardar": "guardar preset de flujo",
             "/api/repo/flujo/presets/activar": "activar preset de flujo",
             "/api/repo/flujo/presets/borrar": "borrar preset de flujo",
             "/api/repo/deshacer": "deshacer", "/api/repo/nomenclatura": "nomenclatura migrar",
             "/api/repo/integracion": "integración de verificar", "/api/grupos/actualizar": "actualizar grupo",
             "/api/repo/memorias/nueva": "nueva memoria", "/api/repo/memorias/aprobar": "aprobar memoria",
             "/api/repo/memorias/archivar": "archivar memoria",
             "/api/grupos/aplicar-flujo": "aplicar flujo al grupo",
             "/api/catalogo/instalar-en": "instalar", "/api/flujos/aplicar": "aplicar flujo",
             "/api/flujos/traer": "traer flujo del Mercado",
             "/api/herramienta/proyectos": "actualizar proyectos", "/api/herramienta/desinstalar": "desinstalar",
             "/api/herramienta/actualizar": "actualizar herramienta", "/api/herramienta/usar": "usar versión",
             "/api/herramienta/anterior": "volver a la versión anterior", "/api/herramienta/reparar": "reparar",
             "/api/cuenta/cerrar": "cerrar sesión", "/api/biblioteca/sincronizar": "sincronizar biblioteca",
             "/api/creador/bajar": "bajar borrador del Creador", "/api/creador/subir": "subir borrador al Creador",
             "/api/catalogo/publicar": "publicar sistema", "/api/agente/decidir": "decidir propuesta del agente",
             "/api/conexiones/conectar": "conectar agente",
             "/api/github/guardar": "configurar respaldo en GitHub", "/api/github/quitar": "quitar respaldo en GitHub",
             "/api/github/respaldar": "respaldar en GitHub", "/api/repo/git": "subir o no uxyngraphar a git", "/api/conexiones/desconectar": "desconectar agente",
             "/api/reportes/enviar": "reportar al autor",
             "/api/mis-sistemas/eliminar": "eliminar sistema (a la papelera)", "/api/mis-sistemas/restaurar": "restaurar de la papelera",
             "/api/mis-sistemas/vaciar": "vaciar papelera", "/api/mis-sistemas/duplicar": "duplicar sistema",
             "/api/mis-sistemas/renombrar": "cambiar el nombre de un sistema", "/api/proyectos/quitar": "quitar proyecto del panel",
             "/api/mis-sistemas/archivar": "archivar en el Taller", "/api/catalogo/archivo/borrar": "borrar archivo de un sistema",
             "/api/catalogo/archivo/renombrar": "renombrar archivo de un sistema",
             "/api/catalogo/importar": "importar sistema (zip, archivos o carpeta)"}
import api_aliases as _api_aliases  # noqa: E402
for _en_path, _es_path in _api_aliases.EN_TO_ES.items():
    if _es_path in AUDITADAS:
        AUDITADAS.setdefault(_en_path, AUDITADAS[_es_path])
class FaltaCampo(ValueError):
    pass
class ProyectoNoRegistrado(ValueError):
    pass
class FaltaConfirmacion(ValueError):
    pass
CODIGOS = [
    (FaltaCampo, "campo_obligatorio", ""),
    (ProyectoNoRegistrado, "proyecto_no_registrado", "registrar"),
    (FaltaConfirmacion, "falta_confirmacion", "confirmar"),
    (transaccion.ProyectoOcupado, "proyecto_ocupado", "reintentar"),
    (remoto.DePago, "de_pago", "comprar"),
    (remoto.NoEncontrado, "no_encontrado", ""),
    (FileNotFoundError, "no_encontrado", ""),
    (FileExistsError, "ya_existe", ""),
    (ValueError, "pedido_invalido", ""),
]
def _sin_sesion(e: BaseException) -> bool:
    """PermissionError del kit por falta de sesión con la cuenta (no un permiso del sistema de archivos, que trae errno)."""
    return isinstance(e, PermissionError) and not isinstance(e, remoto.DePago) and e.errno is None
def codigo_error(e: BaseException) -> tuple[str, str]:
    """(código, acción) de un error de usuario o de conflicto."""
    import protecciones
    if isinstance(e, protecciones.AjustesClaudeInvalidos):
        return "ajustes_claude_invalidos", "corregir_ajustes"
    if _sin_sesion(e):
        return "sin_sesion_cuenta", "iniciar_sesion"
    codigo_uxyn = getattr(e, "codigo", None) if type(e).__name__ in ("AgenteError", "AgentError") else None
    if isinstance(codigo_uxyn, str) and codigo_uxyn:
        # Contrato uxyn 2: SIN_IA → uxyn_sin_ia (la interfaz explica cómo activar una IA), el resto se puede reintentar.
        return f"uxyn_{codigo_uxyn.lower()}", ("configurar_ia" if codigo_uxyn == "SIN_IA" else "reintentar")
    if isinstance(e, PermissionError) and not isinstance(e, remoto.DePago):
        return "sin_permiso", ""
    return next(((c, a) for tipo, c, a in CODIGOS if isinstance(e, tipo)), ("pedido_invalido", ""))
def estado_http(e: BaseException) -> int:
    """Estado HTTP de un error de usuario: 401 sin sesión con la cuenta, 402 de pago, 403 sin permiso en el sistema de
    archivos, 404 lo pedido no existe, 409 conflicto y 400 el resto (pedido mal hecho)."""
    if isinstance(e, ERRORES_CONFLICTO):
        return 409
    if isinstance(e, remoto.DePago):
        return 402
    if isinstance(e, PermissionError):
        return 401 if _sin_sesion(e) else 403
    if isinstance(e, (FileNotFoundError, remoto.NoEncontrado)):
        return 404
    return 400
def _entero(datos: dict, nombre: str, defecto: int | None = None) -> int:
    """Número entero de un campo del pedido (de la URL llega como texto); si no lo es, un error en español."""
    valor = datos.get(nombre) if isinstance(datos, dict) else None
    if valor in (None, ""):
        if defecto is None:
            raise FaltaCampo(f"falta el campo «{nombre}»")
        return defecto
    try:
        if isinstance(valor, bool):
            raise ValueError
        return int(valor)
    except (TypeError, ValueError):
        raise ValueError(f"el campo «{nombre}» debe ser un número entero (llegó «{valor}»)") from None
def _campo(datos: dict, nombre: str, tipo: type | tuple[type, ...] | None = None):
    """Valor obligatorio del pedido; si falta o no es del tipo esperado, un error que la persona entiende."""
    if not isinstance(datos, dict) or datos.get(nombre) is None:
        raise FaltaCampo(f"falta el campo «{nombre}»")
    valor = datos[nombre]
    if tipo is not None and not isinstance(valor, tipo):
        nombres = {list: "una lista", str: "un texto", dict: "un objeto", bool: "verdadero o falso"}
        esperado = nombres.get(tipo, getattr(tipo, "__name__", str(tipo))) if isinstance(tipo, type) else "otro tipo"
        raise ValueError(f"el campo «{nombre}» debe ser {esperado}")
    return valor
def _retirar(raiz: Path, con_trabajo: bool) -> dict:
    import desinstalacion
    return desinstalacion.retirar_de_proyecto(str(raiz), con_trabajo)
def _prohibida(ruta: Path) -> str:
    """Motivo por el que una carpeta nunca es un proyecto (vacío si puede serlo)."""
    ruta = ruta.resolve()
    if ruta.parent == ruta:
        return "es la raíz del sistema"
    if proyectos.misma_carpeta(str(ruta), str(Path.home())):
        return "es tu carpeta personal"
    datos = casa.carpeta().resolve()
    if ruta == datos or datos in ruta.parents or ruta in datos.parents:
        return "es (o contiene) la carpeta de datos de uxyngraphar"
    return ""
def _parece_proyecto(ruta: Path) -> bool:
    return (ruta / ".git").exists() or (ruta / repo.base.CARPETA_RAIZ).is_dir()
def comprobar_carpeta(ruta: Path, datos: dict | None = None) -> None:
    """Lo que hace falta para registrar una carpeta como proyecto: no es /, ni la carpeta personal, ni la de datos, y
    parece un proyecto (repo git o con uxyngraphar) o la persona lo confirma con su nombre en «confirmar»."""
    motivo = _prohibida(ruta)
    if motivo:
        raise ValueError(f"{ruta} {motivo}: elige la carpeta de un proyecto")
    if not _parece_proyecto(ruta) and str((datos or {}).get("confirmar") or "") != ruta.name:
        raise ValueError(f"{ruta} no es un repositorio git ni tiene uxyngraphar: si de verdad es un proyecto, "
                         f"confírmalo enviando «confirmar»: «{ruta.name}»")
def _raiz(datos: dict, escribir: bool = False) -> Path:
    """Carpeta del proyecto del pedido. Para consultar basta con que exista; para cambiar algo tiene que estar
    registrado en «Mis proyectos» (registrar es una acción aparte)."""
    texto = str((datos or {}).get("repo") or "").strip()
    if not texto:
        raise FaltaCampo("falta el campo «repo»")
    ruta = Path(texto).expanduser()
    if not ruta.is_dir():
        raise ValueError("indica la carpeta de un proyecto que exista")
    ruta = ruta.resolve()
    if escribir:
        motivo = _prohibida(ruta)
        if motivo:
            raise ValueError(f"{ruta} {motivo}: no se puede cambiar")
        if not proyectos.registrado(str(ruta)):
            raise ProyectoNoRegistrado(f"{ruta} no está en «Mis proyectos»: añádelo primero (botón «Añadirlo a mis proyectos» o "
                             f"«uxyngraphar proyectos agregar {ruta}»)")
    return ruta
def _confirmado(raiz: Path, datos: dict, accion: str) -> None:
    """Las acciones que borran trabajo o lo mueven exigen «confirmar» con el nombre de la carpeta del proyecto."""
    if str(datos.get("confirmar") or "") != raiz.name:
        raise FaltaConfirmacion(f"{accion}: confirma enviando «confirmar»: «{raiz.name}» (el nombre de la carpeta del proyecto)")
def _escribible(d: dict, accion: str = "", destructiva: bool = False) -> Path:
    raiz = _raiz(d, escribir=True)
    if destructiva:
        _confirmado(raiz, d, accion)
    return raiz
def _flujo_sin_escribir(raiz: Path) -> dict:
    """flujo.uxyn.json del proyecto o, si aún no existe, el inicial en memoria: consultar nunca escribe en el proyecto."""
    return generar.leer_flujo(raiz) if generar.ruta_flujo(raiz).is_file() else dict(generar.esp.FLUJO_INICIAL)
def _estado_repo(d: dict) -> dict:
    raiz = _raiz(d)
    datos: dict = {"ruta": str(raiz), "nombre": raiz.name, "sistemas": repo.estado(raiz), "flujo": None,
                   "registrado": proyectos.registrado(str(raiz))}
    import vocabulario
    datos["vocabulario_pendiente"] = vocabulario.pendientes(raiz)
    datos["memorias_propuestas"] = __import__("memorias_repo").propuestas(raiz)
    if datos["sistemas"] or generar.ruta_flujo(raiz).is_file():
        datos["flujo"] = _flujo_sin_escribir(raiz)
    return datos
def _guardar_flujo(d: dict) -> dict:
    errores = generar.guardar_flujo(_escribible(d), _campo(d, "flujo", dict))
    if errores:
        raise ValueError("; ".join(errores))
    return {"errores": []}


def _presets_proyecto(d: dict) -> list:
    return generar.listar_flujos_proyecto(_raiz(d))


def _guardar_preset_proyecto(d: dict) -> dict:
    fid = generar.guardar_flujo_proyecto(
        _escribible(d), _campo(d, "nombre", str), str(d.get("descripcion") or ""), d.get("id") or None)
    return {"id": fid}


def _activar_preset_proyecto(d: dict) -> dict:
    return generar.activar_flujo_proyecto(_escribible(d), _campo(d, "id", str))


def _borrar_preset_proyecto(d: dict) -> dict:
    generar.borrar_flujo_proyecto(_escribible(d), _campo(d, "id", str))
    return {"ok": True}
def _bienvenida(_d: dict) -> dict:
    datos = casa.leer_json("ultima-instalacion.json", {})
    home = str(casa.carpeta())
    return {**datos, "en_path": herramienta.ar.en_path(herramienta.ar.carpeta_bin(home)), "accesos": herramienta.accesos()}
def version() -> dict:
    return {"version": herramienta.version(), "instalada": herramienta.instalada()}
def _servidor(d: dict) -> dict:
    """Búsqueda en el servidor de sistemas de gobernanza. Sin red responde con «error» (el panel lo muestra) y lo guardado."""
    import fuentes
    salida: dict[str, Any] = {"servidor": None, "error": "", "sistemas": [], "locales": fuentes.locales()}
    try:
        salida["servidor"] = remoto.servidor()
        salida["sistemas"] = remoto.buscar(str(d.get("q") or ""), str(d.get("familia") or ""))
    except (remoto.SinServidor, ValueError) as e:
        salida["error"] = str(e)
    traidos = {(m.parent.parent.parent.name, m.parent.parent.name, m.parent.name)
               for m in remoto.cache().glob(f"*/*/*/{remoto.MARCA_COMPLETO}")} if remoto.cache().is_dir() else set()
    for s in salida["sistemas"]:
        s["traido"] = sorted(v for e, i, v in traidos if e == s.get("editor") and i == s.get("id"))
    return salida
_SINCRONIA: dict[str, Any] = {"en_curso": False, "cuando": None, "resultado": None, "error": ""}
_CANDADO_SINCRONIA = threading.Lock()
