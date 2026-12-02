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

def _reemplazar_textos(c: Path, cambios: list[tuple[str, str]]) -> None:
    for f in sorted(c.rglob("*")):
        rel = f.relative_to(c).as_posix()
        if not f.is_file() or f.suffix.lower() not in TEXTOS or rel.startswith("scripts/comun/") or base.IGNORAR.search(rel):
            continue
        try:
            texto = f.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        nuevo = texto
        for viejo, otro in cambios:
            if viejo and viejo != otro:
                nuevo = nuevo.replace(viejo, otro)
        if nuevo != texto:
            f.write_text(nuevo, encoding="utf-8")


def _errores_nombres(raiz: Path | None) -> dict[str, list[str]]:
    return {pid: errores for pid, (errores, _) in nomenclatura.revisar_catalogo(catalogo._sistemas(raiz)).items()}  # noqa: SLF001


def _comprobar_nuevo(nuevo_id: str, titulo: str, raiz: Path | None, salvo: str | None = None) -> None:
    errores = nomenclatura.problemas_id(nuevo_id) + nomenclatura.problemas_titulo(nuevo_id, titulo)
    otros = [p for p in _ids(raiz) if p != salvo]
    if nuevo_id in otros or (catalogo.catalogo(raiz) / nuevo_id).exists():
        errores.append(f"ya hay un sistema «{nuevo_id}» en el catálogo")
    errores += [f"id «{nuevo_id}»: choca con «{o}» (uno es prefijo del otro)" for o in otros
                if o != nuevo_id and (o.startswith(nuevo_id + "-") or nuevo_id.startswith(o + "-"))]
    if errores:
        raise ValueError("; ".join(errores))


def _copiar(origen: Path, nuevo_id: str, titulo: str, raiz: Path | None, conservar_frases: bool) -> dict:
    """Copia el sistema de `origen` en el catálogo como `nuevo_id`: textos, manifiesto, prefijos y bloques al día.
    Si deja errores de nombres nuevos en el catálogo (frases o prefijos repetidos), deshace la copia y lo explica."""
    m = base.leer_manifiesto(origen)
    viejo_id, viejo_titulo = m["id"], m.get("titulo", "")
    antes = _errores_nombres(raiz)
    destino = catalogo.catalogo(raiz) / nuevo_id
    shutil.copytree(origen, destino, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", base.INTEGRIDAD))
    try:
        _reemplazar_textos(destino, [(viejo_titulo, titulo), (viejo_id, nuevo_id),
                                     (viejo_id.replace("-", " "), nuevo_id.replace("-", " "))])
        nm = base.leer_manifiesto(destino)
        cambiadas = [f for f in nm.get("activacion") or [] if f not in (m.get("activacion") or [])]
        conservadas = [f for f in nm.get("activacion") or [] if f in (m.get("activacion") or [])]
        propias = [nuevo_id, nuevo_id.replace("-", " ")]
        extra = cambiadas + (conservadas if conservar_frases else [])
        nm["activacion"] = list(dict.fromkeys(propias + [f for f in extra if f not in propias]))
        quitadas = [f for f in conservadas if f not in nm["activacion"]]
        nm["id"], nm["titulo"] = nuevo_id, titulo
        usados = {d.get("prefijo") for p, (_, mm) in catalogo._sistemas(raiz).items()  # noqa: SLF001
                  if p not in (nuevo_id, viejo_id if conservar_frases else None) for d in mm.get("fichas", {}).values()}
        if not conservar_frases:
            for d in nm.get("fichas", {}).values():
                d["prefijo"] = nomenclatura.proponer_prefijo(nuevo_id, usados)
                usados.add(d["prefijo"])
        catalogo._escribir_manifiesto(destino, nm)  # noqa: SLF001
        entrada.actualizar(destino)
        despues = _errores_nombres(raiz)
        nuevos = [f"{p}: {e}" for p, es in despues.items() for e in es if p != nuevo_id and e not in antes.get(p, [])]
        propios_antes = len(antes.get(viejo_id, []))
        if len(despues.get(nuevo_id, [])) > propios_antes:
            nuevos += [f"{nuevo_id}: {e}" for e in despues[nuevo_id]]
        if nuevos:
            raise ValueError("no se puede con ese nombre: " + "; ".join(nuevos))
    except BaseException:
        shutil.rmtree(destino, ignore_errors=True)
        raise
    return {"id": nuevo_id, "titulo": titulo, "frases_quitadas": quitadas,
            "prefijos": {t: d["prefijo"] for t, d in nm.get("fichas", {}).items()}}


def duplicar(pid: str, nuevo_id: str, titulo: str, raiz: Path | None = None) -> dict:
    """Copia el sistema con otro id y título (prefijos de fichas nuevos; las frases de activación propias que
    chocarían con el original se quitan). La copia queda en la misma carpeta, justo detrás del original."""
    origen = catalogo.carpeta(pid, raiz)
    nuevo_id, titulo = str(nuevo_id).strip(), " ".join(str(titulo).split())
    _comprobar_nuevo(nuevo_id, titulo, raiz)
    r = _copiar(origen, nuevo_id, titulo, raiz, conservar_frases=False)
    org = leer(raiz)
    carpeta = (org["sistemas"].get(pid) or {}).get("carpeta")
    orden = org["orden"] + sorted(p for p in _ids(raiz) if p not in org["orden"])
    siguiente = orden[orden.index(pid) + 1] if pid in orden and orden.index(pid) + 1 < len(orden) else None
    mover([nuevo_id], carpeta, antes=siguiente if siguiente != nuevo_id else None, raiz=raiz)
    return r


def renombrar(pid: str, titulo: str, nuevo_id: str | None = None, raiz: Path | None = None) -> dict:
    """Cambia el título y, si se da otro id, también el id.

    El título tiene que ser las palabras del id (NOMENCLATURA.md), así que con el mismo id solo cambian tildes y
    mayúsculas. Cambiar el id es seguro de esta forma: se crea el sistema con el id nuevo (mismos prefijos y frases) y
    el anterior va a la papelera, recuperable. Los proyectos que lo tienen instalado siguen con el id anterior hasta que
    instales el nuevo, y un borrador web o una versión publicada no cambian de nombre."""
    origen = catalogo.carpeta(pid, raiz)
    titulo = " ".join(str(titulo).split())
    nuevo_id = str(nuevo_id or pid).strip()
    m = base.leer_manifiesto(origen)
    if nuevo_id == pid:
        errores = nomenclatura.problemas_titulo(pid, titulo)
        if errores:
            raise ValueError("; ".join(errores) + ". El título sigue al id: para otro nombre, cambia también el id")
        _reemplazar_textos(origen, [(m.get("titulo", ""), titulo)])
        m = base.leer_manifiesto(origen)
        m["titulo"] = titulo
        catalogo._escribir_manifiesto(origen, m)  # noqa: SLF001
        entrada.actualizar(origen)
        return {"id": pid, "titulo": titulo, "anterior": None}
    _comprobar_nuevo(nuevo_id, titulo, raiz, salvo=pid)
    org = leer(raiz)
    carpeta = (org["sistemas"].get(pid) or {}).get("carpeta")
    siguiente = next((p for p in org["orden"][org["orden"].index(pid) + 1:]), None) if pid in org["orden"] else None
    (hecho,) = eliminar([pid], raiz)
    try:
        r = _copiar(carpeta_papelera() / hecho["entrada"] / pid, nuevo_id, titulo, raiz, conservar_frases=True)
    except BaseException:
        restaurar(hecho["entrada"], raiz)
        raise
    mover([nuevo_id], carpeta, antes=siguiente, raiz=raiz)
    return {**r, "anterior": {"id": pid, "entrada": hecho["entrada"]}}

from .mis_sistemas import _guardar, _ids, leer  # noqa: E402
from .mis_sistemas_crear import carpeta_papelera, eliminar, mover, restaurar  # noqa: E402

