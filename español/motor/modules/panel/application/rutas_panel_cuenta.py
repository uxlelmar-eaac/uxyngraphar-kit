"""API del panel: una función por ruta, agrupadas por área (catálogo, proyecto, proyectos, flujos guardados,
herramienta). Cada función recibe los datos del pedido (query o JSON) y devuelve lo que va en «ok»."""

from __future__ import annotations

from . import rutas_panel_ayudas as _ayudas
globals().update({k: v for k, v in vars(_ayudas).items() if not k.startswith("__")})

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
# Rutas POST que cambian algo y van al registro de auditoría (M-11): ruta → nombre de la acción.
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

def _cuenta(d: dict) -> dict:
    """Tarjeta «Cuenta» (K01): con qué cuenta está conectado este equipo. «comprobar» pregunta al servidor."""
    datos = remoto.sesion()
    salida: dict[str, Any] = {"servidor": None, "tipo": datos.get("tipo") or "ninguna", "usuario": datos.get("usuario"),
                              "equipo": datos.get("equipo"), "valida": None, "error": ""}
    try:
        salida["servidor"] = remoto.servidor()
    except remoto.SinServidor as e:
        salida["error"] = str(e)
    if datos.get("tipo") == "sesion" and d.get("comprobar"):
        try:
            yo = remoto.quien_soy()
            salida.update(usuario=yo.get("usuario"), equipo=yo.get("equipo"), valida=True)
        except PermissionError:
            salida["valida"] = False
        except remoto.SinServidor as e:
            salida["error"] = str(e)
    return salida


def _cuenta_consultar(d: dict) -> dict:
    r = remoto.consultar_codigo(_campo(d, "codigo_dispositivo", str))
    if r["estado"] == "aprobado":
        sincronizar_en_fondo()
    return r


def _sincronizar() -> None:
    import fuentes
    try:
        r = fuentes.sincronizar_biblioteca()
        _SINCRONIA.update(resultado=r, error="")
    except (remoto.SinServidor, PermissionError, OSError, ValueError) as e:
        _SINCRONIA["error"] = str(e)
    finally:
        _SINCRONIA.update(en_curso=False, cuando=time.time())


def sincronizar_en_fondo(esperar: bool = False) -> bool:
    """Arranca la sincronización si hay sesión del kit y no hay otra en curso. Nunca toca los repos."""
    if remoto.sesion().get("tipo") != "sesion":
        return False
    with _CANDADO_SINCRONIA:
        if _SINCRONIA["en_curso"]:
            return False
        _SINCRONIA["en_curso"] = True
    hilo = threading.Thread(target=_sincronizar, daemon=True, name="uxy-sincronizar")
    hilo.start()
    if esperar:
        hilo.join()
    return True


def _biblioteca(_d: dict) -> dict:
    """Lo que el panel muestra de la biblioteca: lo guardado (sirve sin red) y la última sincronización."""
    datos = remoto.sesion()
    sistemas = []
    for s in remoto._sistemas_biblioteca():  # noqa: SLF001 - lectura de la caché propia
        version = (s["versiones"] or [{}])[0].get("version")
        sistemas.append({"editor": s["editor"], "id": s["id"], "titulo": s["titulo"], "version": version,
                         "origen": s.get("origen"), "de_pago": s.get("de_pago"), "privado": s.get("privado"),
                         "traido": bool(version and remoto.en_cache(s["editor"], s["id"], version))})
    return {"sesion": datos.get("tipo") == "sesion", "usuario": datos.get("usuario"), "sistemas": sistemas,
            **{k: _SINCRONIA[k] for k in ("en_curso", "cuando", "resultado", "error")}}


def _biblioteca_sincronizar(d: dict) -> dict:
    if remoto.sesion().get("tipo") != "sesion":
        raise PermissionError("sin sesión: inicia sesión en la tarjeta «Cuenta» para sincronizar tu biblioteca")
    sincronizar_en_fondo(esperar=bool(d.get("esperar")))
    return _biblioteca(d)


def _creador_sincronizar(accion: str, d: dict) -> dict:
    import creador
    conservar = d.get("conservar") or None
    if conservar not in (None, "web", "local"):
        raise ValueError("conservar: web o local")
    try:
        return (creador.bajar if accion == "bajar" else creador.subir)(_campo(d, "slug", str), conservar)
    except creador.Conflicto as e:
        return {"conflicto": True, "slug": e.slug, "revision_web": e.revision_web, "diferencias": e.diferencias}


def _ia(d: dict) -> tuple[str, str]:
    return _campo(d, "proveedor", str), str(d.get("modelo") or "")


def _creador_mejorar(d: dict) -> dict:
    import ia_local
    pid, rel = _campo(d, "id", str), _campo(d, "rel", str)
    original = d["contenido"] if isinstance(d.get("contenido"), str) else catalogo.leer_archivo(pid, rel)
    r = ia_local.mejorar(*_ia(d), rel, original, str(d.get("instruccion") or ""))
    return {"id": pid, "rel": rel, "original": original, "propuesta": r["propuesta"], "modelo": r["modelo"]}


def _mejorar_fragmento(d: dict) -> dict:
    """«Mejorar» de la revisión de archivos: la IA reescribe solo el fragmento elegido, con el archivo como contexto."""
    import ia_local
    pid, rel, fragmento = _campo(d, "id", str), _campo(d, "rel", str), _campo(d, "fragmento", str)
    proveedor, modelo = _ia(d)
    if proveedor == "agente":  # «uxyn (tu cuenta)» no completa texto suelto: la IA de la cuenta sí
        proveedor, modelo = "servidor", ""
    r = ia_local.mejorar_fragmento(proveedor, modelo, rel, catalogo.leer_archivo(pid, rel), fragmento,
                                   str(d.get("instruccion") or ""))
    return {"id": pid, "rel": rel, "fragmento": fragmento, "propuesta": r["propuesta"], "modelo": r["modelo"]}


def _creador_revisar(d: dict) -> dict:
    import creador
    import ia_local
    pid = _campo(d, "id", str)
    return ia_local.revisar(*_ia(d), creador.leer(catalogo.catalogo(), pid))


def _creador_chat(d: dict) -> dict:
    import creador
    import ia_local
    pid = _campo(d, "id", str)
    archivos = creador.leer(catalogo.catalogo(), pid)
    contexto = "\n\n".join(f"=== {r} ===\n{t}" for r, t in sorted(archivos.items()))[:60_000]
    simulador = bool(d.get("simulador"))
    sistema = (("Actúa como el agente que trabaja con este sistema de gobernanza: sigue sus reglas, límites y "
                "permisos al pie de la letra y dilo cuando algo no te lo permite.") if simulador else
               "Ayudas a escribir este sistema de gobernanza de uxyngraphar. Responde en español, breve y concreto.")
    proveedor, modelo = _ia(d)
    return ia_local.completar(proveedor, list(_campo(d, "mensajes", list)),
                              f"{sistema}\n\nArchivos del sistema:\n{contexto}", modelo)


def _conflicto(e) -> dict:
    return {"conflicto": True, "slug": e.slug, "revision_web": e.revision_web, "diferencias": e.diferencias}


def _agente_turno(d: dict) -> dict:
    import agente
    import creador
    pid = d.get("id") or None
    if pid and (catalogo.catalogo() / str(pid) / catalogo.base.MANIFIESTO).is_file():
        # Solo si está en este equipo: un borrador que solo vive en la web se mejora allí directamente.
        try:
            creador.subir(str(pid))
        except creador.Conflicto as e:
            return _conflicto(e)
    conversacion = d.get("conversacion")
    r = agente.turno(_campo(d, "mensaje", str), _entero(d, "conversacion") if conversacion else None, pid,
                     str(d.get("modelo") or ""), d.get("adjuntos") or None, d.get("progreso") or None)
    nuevo = r.get("borrador") if isinstance(r, dict) else None
    if nuevo and nuevo != pid:
        # El agente creó un sistema nuevo: se trae a este equipo para que aparezca en «Mis sistemas».
        try:
            creador.bajar(str(nuevo))
            r["traido"] = str(nuevo)
        except creador.Conflicto as e:
            r["conflicto_al_traer"] = _conflicto(e)
        except Exception as e:  # noqa: BLE001 — el turno ya se hizo; se avisa sin perderlo
            r["error_al_traer"] = str(e)
    return r


def _agente_decidir(d: dict) -> dict:
    import agente
    import creador
    slug = _campo(d, "slug", str)
    aceptar = [str(x) for x in d.get("aceptar") or []]
    r = agente.decidir(slug, _entero(d, "propuesta"), aceptar, [str(x) for x in d.get("rechazar") or []],
                       forzar=d.get("forzar") is True)
    if r.get("desfasada"):
        return r
    if aceptar:
        try:
            creador.bajar(slug)
        except creador.Conflicto as e:
            return {**_conflicto(e), "propuesta": r}
    return {"propuesta": r, "traido": bool(aceptar)}


def _borrador_web(slug: str) -> dict:
    """Un borrador de la web con TODOS sus archivos, para verlo en el Taller sin traerlo (solo lectura)."""
    import creador
    if not __import__("uxyn_base").ID_VALIDO.match(slug):
        raise ValueError(f"borrador inválido «{slug}»")
    revision, archivos = creador._web(slug)
    return {"slug": slug, "revision": revision, "rutas": sorted(archivos), "archivos": archivos}


def _importar(d: dict) -> dict:
    """Crea un sistema con el esqueleto completo a partir de un zip, varios archivos o una carpeta del equipo."""
    import base64
    import importar
    if d.get("zip"):
        try:
            archivos = importar.desde_zip(base64.b64decode(str(d["zip"]), validate=True))
        except ValueError as e:
            raise ValueError(f"zip: {e}") from None
    elif d.get("archivos"):
        archivos = importar.desde_lista(_campo(d, "archivos", list))
    elif d.get("carpeta"):
        archivos = importar.desde_carpeta(Path(_campo(d, "carpeta", str)))
    else:
        raise ValueError("manda «zip», «archivos» o «carpeta»")
    return importar.importar(archivos, pid=str(d.get("id") or "").strip(), titulo=str(d.get("titulo") or "").strip(),
                             descripcion=str(d.get("descripcion") or "").strip(), familia=str(d.get("familia") or ""),
                             aplicar=d.get("aplicar", True) is not False, nombre_origen=str(d.get("nombre") or ""),
                             modo=str(d.get("modo") or "auto"))


def _flujos_mercado() -> dict:
    try:
        r = remoto._json("/flujos")  # noqa: SLF001 - cliente HTTP del propio kit
        return {"flujos": r.get("flujos", []) if isinstance(r, dict) else []}
    except (remoto.SinServidor, remoto.NoEncontrado, OSError, ValueError) as e:
        return {"flujos": [], "error": str(e)}


def _reporte(d: dict, enviar: bool) -> dict:
    """Vista previa (lo que saldría del equipo) o envío de exactamente eso; ver `reportes`."""
    import reportes
    datos = reportes.armar(_campo(d, "ref", str), _campo(d, "tipo", str), _campo(d, "texto", str),
                           _raiz(d) if d.get("repo") else None)
    salida = {"datos": datos, "vista_previa": reportes.vista_previa(datos)}
    return {**salida, **reportes.enviar(datos)} if enviar else salida


def _instalar_en(ruta: str, ids: list[str]) -> dict:
    """Instala en un proyecto los sistemas que aún no tenga (para instalar desde el catálogo en varios a la vez)."""
    fila = {"ruta": ruta, "instalados": [], "error": ""}
    try:
        raiz = _raiz({"repo": ruta}, escribir=True)
        faltan = [p for p in ids if not repo.carpeta_instalada(raiz, p).exists()]
        fila["instalados"] = repo.instalar(raiz, faltan) if faltan else []
    except ERRORES_USUARIO + ERRORES_CONFLICTO as e:
        fila["error"] = str(e)
    return fila


def _diagnostico(d: dict) -> dict:
    import diagnostico
    datos = diagnostico.informe()
    return diagnostico.anonimizar(datos) if d.get("anonimizar") else datos


def _integracion(d: dict) -> dict:
    import integracion
    raiz = _escribible(d)
    tipo, accion = _campo(d, "tipo", str), _campo(d, "accion", str)
    if accion not in ("agregar", "quitar"):
        raise ValueError("accion: agregar o quitar")
    integracion.agregar(raiz, tipo) if accion == "agregar" else integracion.quitar(raiz, tipo)
    return integracion.estado(raiz)


def _registrados(rutas: list) -> list[str]:
    """Solo proyectos registrados: aplicar un flujo instala sistemas y escribe FLUJO.json."""
    return [str(_raiz({"repo": r}, escribir=True)) for r in rutas]


def _agregar(d: dict) -> list[str]:
    rutas = list(d.get("rutas") or ([d["ruta"]] if d.get("ruta") else []))
    if not rutas:
        raise FaltaCampo("falta el campo «rutas»")
    for r in rutas:
        ruta = Path(str(r or "")).expanduser()
        if ruta.is_dir():
            comprobar_carpeta(ruta.resolve(), d if len(rutas) == 1 else None)
    return proyectos.agregar(rutas)

