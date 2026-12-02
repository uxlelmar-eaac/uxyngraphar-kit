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

def crear_carpeta(nombre, padre=None, raiz: Path | None = None) -> dict:
    org = leer(raiz)
    nombre = _nombre(nombre)
    if padre:
        _carpeta(org, padre)
    _hermana_repetida(org, nombre, padre or None)
    org["carpetas"].append({"id": "c-" + secrets.token_hex(4), "nombre": nombre, "padre": padre or None})
    return _guardar(raiz, org)


def renombrar_carpeta(cid, nombre, raiz: Path | None = None) -> dict:
    org = leer(raiz)
    c = _carpeta(org, cid)
    nombre = _nombre(nombre)
    _hermana_repetida(org, nombre, c["padre"], salvo=cid)
    c["nombre"] = nombre
    return _guardar(raiz, org)


def mover_carpeta(cid, padre=None, antes=None, raiz: Path | None = None) -> dict:
    """Mete la carpeta dentro de `padre` (None: la raíz) y, con `antes`, la coloca delante de esa carpeta hermana."""
    org = leer(raiz)
    c = _carpeta(org, cid)
    if padre:
        _carpeta(org, padre)
        if padre == cid or padre in _descendientes(org, cid):
            raise ValueError("una carpeta no puede ir dentro de sí misma")
    _hermana_repetida(org, c["nombre"], padre or None, salvo=cid)
    c["padre"] = padre or None
    resto = [x for x in org["carpetas"] if x["id"] != cid]
    i = next((n for n, x in enumerate(resto) if x["id"] == antes), len(resto)) if antes else len(resto)
    org["carpetas"] = resto[:i] + [c] + resto[i:]
    return _guardar(raiz, org)


def contenido_carpeta(cid, raiz: Path | None = None) -> dict:
    """Subcarpetas y sistemas que hay dentro (a cualquier profundidad)."""
    org = leer(raiz)
    _carpeta(org, cid)
    todas = {cid} | _descendientes(org, cid)
    return {"carpetas": len(todas) - 1, "sistemas": sorted(p for p, s in org["sistemas"].items() if s["carpeta"] in todas)}


def borrar_carpeta(cid, confirmar: bool = False, raiz: Path | None = None) -> dict:
    """Borra la carpeta y sus subcarpetas; sus sistemas pasan a la raíz. Si tiene algo dentro, pide `confirmar`.
    No borra ningún sistema."""
    dentro = contenido_carpeta(cid, raiz)
    if (dentro["sistemas"] or dentro["carpetas"]) and not confirmar:
        raise ValueError(f"la carpeta tiene {len(dentro['sistemas'])} sistema(s) y {dentro['carpetas']} subcarpeta(s): "
                         "confírmalo (los sistemas pasan a la raíz; no se borra ninguno)")
    org = leer(raiz)
    todas = {cid} | _descendientes(org, cid)
    org["carpetas"] = [c for c in org["carpetas"] if c["id"] not in todas]
    for pid in [p for p, s in org["sistemas"].items() if s["carpeta"] in todas]:
        del org["sistemas"][pid]
    return _guardar(raiz, org)


def mover(ids: list, carpeta=None, antes=None, raiz: Path | None = None) -> dict:
    """Mete los sistemas en `carpeta` (None: la raíz) y, con `antes`, los coloca delante de ese sistema; si no, al final
    de la carpeta."""
    org = leer(raiz)
    existentes = _ids_mios(raiz)
    if carpeta:
        _carpeta(org, carpeta)
    limpios = list(dict.fromkeys(str(i) for i in ids))
    if not limpios:
        raise ValueError("no hay sistemas que mover")
    for pid in limpios:
        if pid not in existentes:
            raise FileNotFoundError(f"«{pid}» no está entre tus sistemas (catálogo, borradores web, papelera)")
        if carpeta:
            org["sistemas"][pid] = {"carpeta": carpeta}
        else:
            org["sistemas"].pop(pid, None)
    orden = org["orden"] + sorted(p for p in existentes if p not in org["orden"])
    orden = [p for p in orden if p not in limpios]
    if antes and antes in orden:
        i = orden.index(antes)
    else:
        dela = [n for n, p in enumerate(orden) if (org["sistemas"].get(p) or {}).get("carpeta") == (carpeta or None)]
        i = dela[-1] + 1 if dela else len(orden)
    org["orden"] = orden[:i] + limpios + orden[i:]
    return _guardar(raiz, org)


def arbol(raiz: Path | None = None) -> list[str]:
    """Líneas de texto con las carpetas y sus sistemas (para la CLI)."""
    v = vista(raiz)
    lineas: list[str] = []

    def pintar(padre, nivel: int) -> None:
        for c in [c for c in v["carpetas"] if c["padre"] == padre]:
            lineas.append(f"{'  ' * nivel}{c['nombre']}/")
            pintar(c["id"], nivel + 1)
        for s in [s for s in v["sistemas"] if s["carpeta"] == padre]:
            estado = {"web": "solo en la web", "papelera": "en la papelera"}.get(
                s["estado"], "valida" if not s["errores"] else f"{len(s['errores'])} error(es)") + (", archivado" if s["archivado"] else "")
            lineas.append(f"{'  ' * nivel}- {s['id']}  {s['version']}  {s['titulo']}  ({estado})")

    pintar(None, 0)
    return lineas


def archivados() -> list[str]:
    """Ids que la persona ya no trabaja en el Taller (`archivados.json` de la carpeta de uxyngraphar). Sirve también para
    borradores que solo están en la web: archivar solo los oculta en este equipo; no borra nada en ningún sitio."""
    datos = casa.leer_json(ARCHIVADOS, {})
    ids = datos.get("ids", []) if isinstance(datos, dict) else []
    return sorted({i for i in ids if isinstance(i, str) and ID_ARCHIVABLE.match(i) and len(i) <= 80})


def archivar(ids: list, archivar: bool = True) -> list[str]:
    """Archiva (o vuelve a traer al Taller) los ids dados. Devuelve la lista completa de archivados."""
    limpios = [str(i).strip() for i in ids]
    if not limpios:
        raise ValueError("no hay sistemas que archivar")
    for i in limpios:
        if not ID_ARCHIVABLE.match(i) or len(i) > 80:
            raise ValueError(f"id no válido «{i}»")
    actuales = set(archivados())
    nuevos = sorted(actuales | set(limpios)) if archivar else sorted(actuales - set(limpios))
    casa.escribir_json(ARCHIVADOS, {"formato": 1, "ids": nuevos})
    return nuevos


def carpeta_papelera() -> Path:
    return casa.carpeta() / PAPELERA


def instalado_en(pid: str) -> list[str]:
    """Proyectos registrados en el panel que tienen instalado este sistema."""
    import proyectos
    try:
        return [p.get("nombre") or p.get("ruta", "") for p in proyectos.resumenes()
                if p.get("existe") and pid in (p.get("sistemas") or [])]
    except Exception:  # noqa: BLE001 - un proyecto ilegible no impide eliminar
        return []


def avisos_eliminar(pid: str, raiz: Path | None = None) -> dict:
    """Lo que conviene saber antes de eliminar: dónde está instalado. Los borradores web y lo publicado los añade la web
    (con la sesión); en ningún caso se tocan."""
    catalogo.carpeta(pid, raiz)
    return {"id": pid, "proyectos": instalado_en(pid)}


def eliminar(ids: list, raiz: Path | None = None) -> list[dict]:
    """Mueve los sistemas a la papelera (recuperables con `restaurar`). No toca proyectos ni el servidor."""
    org = leer(raiz)
    limpios = list(dict.fromkeys(str(i) for i in ids))
    if not limpios:
        raise ValueError("no hay sistemas que eliminar")
    origenes = [(pid, catalogo.carpeta(pid, raiz)) for pid in limpios]   # todos existen antes de mover ninguno
    nombres = {c["id"]: c["nombre"] for c in org["carpetas"]}
    hechos = []
    for pid, origen in origenes:
        m = base.leer_manifiesto(origen)
        sello = time.strftime("%Y%m%d-%H%M%S")
        nombre, n = f"{sello}-{pid}", 1
        while (carpeta_papelera() / nombre).exists():
            n += 1
            nombre = f"{sello}-{pid}-{n}"
        destino = carpeta_papelera() / nombre
        destino.mkdir(parents=True)
        carpeta = (org["sistemas"].get(pid) or {}).get("carpeta")
        vecinos = [p for p in org["orden"] if (org["sistemas"].get(p) or {}).get("carpeta") == carpeta]
        siguiente = vecinos[vecinos.index(pid) + 1] if pid in vecinos and vecinos.index(pid) + 1 < len(vecinos) else None
        meta = {"formato": 1, "id": pid, "titulo": m.get("titulo", pid), "version": m.get("version", ""),
                "familia": m.get("familia", ""), "eliminado": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "catalogo": str(catalogo.catalogo(raiz)), "carpeta": carpeta, "nombre_carpeta": nombres.get(carpeta), "siguiente": siguiente}
        try:
            shutil.move(str(origen), str(destino / pid))
        except BaseException:
            shutil.rmtree(destino, ignore_errors=True)
            raise
        (destino / META).write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        hechos.append({"entrada": nombre, "id": pid, "titulo": meta["titulo"]})
    _guardar(raiz, org)
    return hechos


def _entrada(nombre) -> Path:
    nombre = str(nombre or "")
    if not ENTRADA_VALIDA.match(nombre):
        raise ValueError(f"no hay nada en la papelera con el nombre «{nombre}»")
    ruta = carpeta_papelera() / nombre
    if not (ruta / META).is_file():
        raise FileNotFoundError(f"no hay nada en la papelera con el nombre «{nombre}»")
    return ruta


def papelera(raiz: Path | None = None) -> list[dict]:
    """Lo que hay en la papelera, lo más reciente primero (con «choca» si ya hay un sistema con ese id)."""
    c = carpeta_papelera()
    existentes = set(_ids(raiz)) if catalogo.catalogo(raiz).is_dir() else set()
    salida = []
    for d in sorted(c.iterdir(), reverse=True) if c.is_dir() else []:
        try:
            meta = json.loads((d / META).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(meta, dict) and (d / str(meta.get("id"))).is_dir():
            salida.append({**meta, "entrada": d.name, "choca": meta.get("id") in existentes})
    return salida


def resolver_entrada(valor: str, raiz: Path | None = None) -> str:
    """El nombre de la entrada de la papelera: el dado o, si es un id, su entrada más reciente."""
    if ENTRADA_VALIDA.match(str(valor or "")) and (carpeta_papelera() / str(valor) / META).is_file():
        return str(valor)
    for e in papelera(raiz):
        if e["id"] == valor:
            return e["entrada"]
    raise FileNotFoundError(f"no hay nada en la papelera con el nombre o id «{valor}» (uxyngraphar papelera)")


def restaurar(nombre, raiz: Path | None = None) -> dict:
    """Devuelve el sistema al catálogo (y a su carpeta si aún existe)."""
    d = _entrada(nombre)
    meta = json.loads((d / META).read_text(encoding="utf-8"))
    pid = str(meta["id"])
    destino = catalogo.catalogo(raiz) / pid
    if destino.exists():
        raise FileExistsError(f"ya hay un sistema «{pid}» en el catálogo: cámbiale el nombre o elimínalo antes de restaurar este")
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(d / pid), str(destino))
    shutil.rmtree(d, ignore_errors=True)
    org = leer(raiz)
    carpeta = meta.get("carpeta") if any(c["id"] == meta.get("carpeta") for c in org["carpetas"]) else None
    siguiente = meta.get("siguiente")
    if siguiente not in org["orden"] or (org["sistemas"].get(siguiente) or {}).get("carpeta") != carpeta:
        siguiente = None
    if carpeta or siguiente:
        mover([pid], carpeta, antes=siguiente, raiz=raiz)   # vuelve a su carpeta y a su sitio
    return {"id": pid, "titulo": meta.get("titulo", pid), "carpeta": meta.get("nombre_carpeta") if carpeta else None}


def vaciar(nombre=None) -> int:
    """Borra para siempre una entrada de la papelera (o toda si no se da). Devuelve cuántas borró."""
    if nombre:
        shutil.rmtree(_entrada(nombre))
        return 1
    c = carpeta_papelera()
    entradas = [d for d in c.iterdir() if d.is_dir() and ENTRADA_VALIDA.match(d.name)] if c.is_dir() else []
    for d in entradas:
        shutil.rmtree(d)
    return len(entradas)

from .mis_sistemas import (  # noqa: E402
    ARCHIVADOS,
    ID_ARCHIVABLE,
    _carpeta,
    _descendientes,
    _guardar,
    _hermana_repetida,
    _ids,
    _ids_mios,
    _nombre,
    leer,
    vista,
)

