"""«Mis sistemas»: organizar y gestionar los sistemas que escribe la persona.

Una sola fuente para el Taller y Mis sistemas (`vista()`): la unión de los sistemas del catálogo local, los borradores
web de la cuenta (aunque no estén en este equipo), los de la papelera y los archivados, cada uno con su estado
(«local», «web», «papelera»), si está archivado y en qué proyectos está instalado. Las dos vistas enseñan los mismos ids.

Organizar: carpetas (anidadas) y orden manual. Es solo una vista: se guarda en `.organizacion.json` dentro de la
carpeta del catálogo y no mueve ni cambia las carpetas de los sistemas, así que la CLI, el Taller y una versión
anterior del kit los siguen encontrando igual. Lo que falta en ese archivo se ve en la raíz y lo que ya no existe
se olvida solo.

Gestionar: eliminar (a la papelera de `<carpeta de uxyngraphar>/papelera/`, recuperable), restaurar, vaciar,
duplicar y cambiar el nombre. Nada de esto toca el servidor: un borrador web o una versión publicada siguen allí.
"""
from __future__ import annotations
import json
import os
import re
import secrets
import shutil
import tempfile
import time
from pathlib import Path
import casa
import catalogo
import entrada
import nomenclatura
base = catalogo.base
ARCHIVO = ".organizacion.json"
PAPELERA = "papelera"
META = "papelera.json"
MAX_NOMBRE = 40
TEXTOS = {".md", ".json", ".py", ".txt", ".yml", ".yaml", ".toml", ".csv"}
ENTRADA_VALIDA = re.compile(r"^\d{8}-\d{6}-[a-z]+(?:-[a-z]+)*(?:-\d+)?$")
def _archivo(raiz: Path | None) -> Path:
    return catalogo.catalogo(raiz) / ARCHIVO
def _vacia() -> dict:
    return {"formato": 1, "carpetas": [], "sistemas": {}, "orden": []}
def _escribir(raiz: Path | None, org: dict) -> None:
    ruta = _archivo(raiz)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".organizacion-", suffix=".tmp", dir=ruta.parent)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(org, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, ruta)
def _limpia(datos, ids: list[str]) -> dict:
    """Organización sin carpetas repetidas ni ciclos y sin sistemas que ya no están en el catálogo."""
    org = _vacia()
    if not isinstance(datos, dict):
        datos = {}
    vistos: set[str] = set()
    crudas = [c for c in datos.get("carpetas") or [] if isinstance(c, dict)]
    for c in crudas:
        cid, nombre = c.get("id"), " ".join(str(c.get("nombre") or "").split())[:MAX_NOMBRE]
        if isinstance(cid, str) and cid not in vistos and nombre:
            vistos.add(cid)
            org["carpetas"].append({"id": cid, "nombre": nombre, "padre": c.get("padre") if isinstance(c.get("padre"), str) else None})
    padres = {c["id"]: c["padre"] for c in org["carpetas"]}
    for c in org["carpetas"]:
        if c["padre"] not in padres:
            c["padre"] = None
            continue
        # un ciclo (a dentro de b dentro de a) se rompe subiendo la carpeta a la raíz
        actual, recorridas = c["padre"], {c["id"]}
        while actual is not None:
            if actual in recorridas:
                c["padre"] = None
                break
            recorridas.add(actual)
            actual = padres.get(actual)
        padres[c["id"]] = c["padre"]
    existentes = set(ids)
    for pid, s in (datos.get("sistemas") or {}).items():
        if pid in existentes and isinstance(s, dict) and s.get("carpeta") in vistos:
            org["sistemas"][pid] = {"carpeta": s["carpeta"]}
    org["orden"] = [p for p in dict.fromkeys(datos.get("orden") or []) if isinstance(p, str) and p in existentes]
    return org
def _ids(raiz: Path | None) -> list[str]:
    """Sistemas del catálogo local (los que existen en disco)."""
    return list(catalogo._sistemas(raiz))  # noqa: SLF001
def _ids_mios(raiz: Path | None) -> list[str]:
    """Todo lo que «Mis sistemas» puede ordenar: catálogo local, borradores web recordados, papelera y archivados.
    Sin red no se olvida la carpeta de un borrador web: se usa la última lista conocida."""
    ids = dict.fromkeys(_ids(raiz))
    for b in _borradores_recordados():
        ids.setdefault(str(b.get("slug")), None)
    for e in papelera(raiz):
        ids.setdefault(str(e.get("id")), None)
    for a in archivados():
        ids.setdefault(a, None)
    return [i for i in ids if i and ID_ARCHIVABLE.match(i)]
def leer(raiz: Path | None = None) -> dict:
    """La organización guardada y limpia (si había entradas viejas, se guarda ya sin ellas)."""
    ruta = _archivo(raiz)
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        datos = {}
    org = _limpia(datos, _ids_mios(raiz))
    if ruta.is_file() and datos != org:
        _escribir(raiz, org)
    return org
def _guardar(raiz: Path | None, org: dict) -> dict:
    org = _limpia(org, _ids_mios(raiz))
    _escribir(raiz, org)
    return org
BORRADORES_WEB = "borradores-web.json"
def _borradores_recordados() -> list[dict]:
    """La última lista de borradores web que se leyó con sesión (de este servidor)."""
    import remoto
    datos = casa.leer_json(BORRADORES_WEB, {})
    filas = (datos.get(remoto.servidor() or "") or {}).get("borradores", []) if isinstance(datos, dict) else []
    return [f for f in filas if isinstance(f, dict) and isinstance(f.get("slug"), str) and ID_ARCHIVABLE.match(f["slug"])]
def borradores_web() -> tuple[list[dict], str]:
    """(borradores, estado): «al_dia» si se leyeron ahora, «recordados» si el servidor no respondió y se usa la última
    lista conocida, «sin_sesion» si no hay sesión (entonces no hay borradores que enseñar)."""
    import creador
    import remoto
    try:
        filas = creador.borradores()
    except PermissionError:
        return [], "sin_sesion"
    except (remoto.SinServidor, remoto.NoEncontrado, OSError, ValueError):
        return _borradores_recordados(), "recordados"
    limpias = [{"slug": f["slug"], "titulo": str(f.get("titulo") or f["slug"]),
                "publicado": bool(f.get("version_publicada") or f.get("publicado"))}
               for f in filas if isinstance(f, dict) and isinstance(f.get("slug"), str) and ID_ARCHIVABLE.match(f["slug"])]
    datos = casa.leer_json(BORRADORES_WEB, {})
    datos = datos if isinstance(datos, dict) else {}
    datos[remoto.servidor() or ""] = {"cuando": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "borradores": limpias}
    casa.escribir_json(BORRADORES_WEB, datos)
    return limpias, "al_dia"
def _instalados_por_sistema() -> dict[str, list[str]]:
    """id → nombres de los proyectos registrados que lo tienen instalado (lectura ligera, sin comprobar integridad)."""
    import generar
    import proyectos
    salida: dict[str, list[str]] = {}
    for r in proyectos.listar():
        carpeta = Path(r)
        if not carpeta.is_dir():
            continue
        try:
            for m in generar.instalados(carpeta):
                salida.setdefault(str(m.get("id")), []).append(carpeta.name)
        except (OSError, ValueError):
            continue
    return salida
def _implementado(pid: str, raiz: Path | None) -> bool | None:
    """¿Pasa la compuerta «implementado»? (None si no se pudo evaluar)."""
    try:
        import implementado
        return bool(implementado.evaluar(catalogo.carpeta(pid, raiz))["implementado"])
    except Exception:  # noqa: BLE001 - la insignia nunca rompe la lista
        return None
def vista(raiz: Path | None = None, con_web: bool = True) -> dict:
    """Carpetas, orden y TODOS mis sistemas para el Taller y «Mis sistemas» (la misma lista en las dos vistas).

    Cada sistema: id, título, «estado» (local: en el catálogo de este equipo; web: solo en la web; papelera: eliminado
    en este equipo y recuperable), «web» (tiene borrador en la cuenta), «publicado», «archivado» (oculto en el Taller),
    «instalado» (proyectos), su carpeta y, si está en la papelera, la «entrada» para restaurarlo."""
    org = leer(raiz)
    posicion = {pid: i for i, pid in enumerate(org["orden"])}
    web, estado_web = borradores_web() if con_web else (_borradores_recordados(), "recordados")
    por_web = {b["slug"]: b for b in web}
    ocultos = set(archivados())
    instalados = _instalados_por_sistema()
    sistemas: list[dict] = []

    def agregar(pid: str, estado: str, **datos) -> None:
        b = por_web.get(pid)
        sistemas.append({"id": pid, "titulo": datos.get("titulo") or (b or {}).get("titulo") or pid,
                         "descripcion": datos.get("descripcion", ""), "familia": datos.get("familia", ""),
                         "version": datos.get("version", ""), "errores": datos.get("errores", []),
                         "avisos": datos.get("avisos", []), "estado": estado, "local": estado == "local",
                         "web": b is not None, "publicado": bool(b and b.get("publicado")),
                         "archivado": pid in ocultos, "instalado": instalados.get(pid, []),
                         "entrada": datos.get("entrada"), "implementado": datos.get("implementado"),
                         "carpeta": (org["sistemas"].get(pid) or {}).get("carpeta")})

    vistos: set[str] = set()
    for m in catalogo.listar(raiz):
        vistos.add(m["id"])
        agregar(m["id"], "local", titulo=m.get("titulo"), descripcion=m.get("descripcion", ""), familia=m.get("familia", ""),
                version=m.get("version", ""), errores=m.get("errores", []), avisos=m.get("avisos", []),
                implementado=_implementado(m["id"], raiz))
    for e in papelera(raiz):   # lo más reciente primero: una entrada por id
        if e["id"] not in vistos:
            vistos.add(e["id"])
            agregar(e["id"], "papelera", titulo=e.get("titulo"), familia=e.get("familia", ""), version=e.get("version", ""),
                    entrada=e["entrada"])
    for b in web:
        if b["slug"] not in vistos:
            vistos.add(b["slug"])
            agregar(b["slug"], "web")
    sistemas.sort(key=lambda x: (posicion.get(x["id"], len(posicion)), x["titulo"].lower()))
    return {"carpetas": org["carpetas"], "orden": [x["id"] for x in sistemas], "sistemas": sistemas, "archivados": sorted(ocultos),
            "catalogo": str(catalogo.catalogo(raiz)), "papelera": len(papelera(raiz)), "web": estado_web}
def _carpeta(org: dict, cid) -> dict:
    for c in org["carpetas"]:
        if c["id"] == cid:
            return c
    raise FileNotFoundError("esa carpeta ya no existe; recarga la página")
def _nombre(valor) -> str:
    nombre = " ".join(str(valor or "").split())
    if not nombre:
        raise ValueError("falta el nombre de la carpeta")
    if len(nombre) > MAX_NOMBRE:
        raise ValueError(f"el nombre de la carpeta es demasiado largo (máximo {MAX_NOMBRE} caracteres)")
    return nombre
def _hermana_repetida(org: dict, nombre: str, padre, salvo=None) -> None:
    if any(c["nombre"].lower() == nombre.lower() and c["padre"] == padre and c["id"] != salvo for c in org["carpetas"]):
        raise FileExistsError(f"ya hay una carpeta «{nombre}» ahí")
def _descendientes(org: dict, cid: str) -> set[str]:
    salida, pendientes = set(), [cid]
    while pendientes:
        actual = pendientes.pop()
        for c in org["carpetas"]:
            if c["padre"] == actual and c["id"] not in salida:
                salida.add(c["id"])
                pendientes.append(c["id"])
    return salida
ARCHIVADOS = "archivados.json"
ID_ARCHIVABLE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

from .mis_sistemas_crear import crear_carpeta, renombrar_carpeta, mover_carpeta, contenido_carpeta, borrar_carpeta, mover, arbol, archivados, archivar, carpeta_papelera, instalado_en, avisos_eliminar, eliminar, _entrada, papelera, resolver_entrada, restaurar, vaciar  # noqa: E402
from .mis_sistemas_reemplazar import _reemplazar_textos, _errores_nombres, _comprobar_nuevo, _copiar, duplicar, renombrar  # noqa: E402

