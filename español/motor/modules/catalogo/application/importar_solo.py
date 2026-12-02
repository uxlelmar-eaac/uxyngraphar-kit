"""Importar sin perder nada: un zip, varios archivos o una carpeta se adaptan al esqueleto completo de un sistema.

Primero se crea el esqueleto de serie (`catalogo.crear`: núcleo, prompts/, config/ y las piezas con contenido de
arranque) y después se colocan encima los archivos de la persona:

  - los reconocibles van a su sitio (readme.uxyn.md, limites.uxyn.md… en la raíz; `docs/` → `referencia/`, `templates/` →
    `plantillas/`, prompts sueltos → `prompts/`, configuraciones sueltas → `config/`…) y sustituyen al de la base;
  - `sistema.uxyn.json` y los JSON de `config/` que chocan con los de la base se fusionan: los valores de la persona mandan;
  - todo lo demás se conserva en su ruta relativa original (con el nombre saneado a ASCII sin espacios si hace falta),
    incluidos los binarios;
  - lo que la construcción añade sola (`integridad.uxyn.json`, `scripts/comun/`) se guarda en `importado/` en vez de tirarlo.

Solo se ignora basura de sistema (`__MACOSX/`, `.DS_Store`, `__pycache__/`, `*.pyc`, `.git/`), y se dice cuál.
Devuelve el resumen: qué se mapeó, qué puso la base, qué se conservó tal cual, qué se fusionó y qué se renombró.
"""
from __future__ import annotations

import base64
import io
import json
import re
import shutil
import stat
import tempfile
import unicodedata
import zipfile
from pathlib import Path

import catalogo
import entrada
import especificacion as esp
import nomenclatura

base = esp.base

MAX_ARCHIVOS = 400
MAX_BYTES_TOTAL = 20 * 1024 * 1024
OCULTA = ".importando-"
BASURA = re.compile(r"(?:^|/)(?:__MACOSX|\.git|__pycache__|node_modules)(?:/|$)|(?:^|/)(?:\.DS_Store|Thumbs\.db|desktop\.ini)$|\.pyc$")
NUCLEO_RAIZ = {n.lower(): n for n in (*base.NUCLEO, "CHANGELOG.md", "HERRAMIENTAS.md", "COMPONENTES.md")}
CARPETAS = {
    "proceso": "proceso", "fases": "proceso", "flujos": "proceso", "flows": "proceso", "workflows": "proceso",
    "skills": "skills", "skill": "skills",
    "plantillas": "plantillas", "plantilla": "plantillas", "templates": "plantillas", "template": "plantillas",
    "referencia": "referencia", "referencias": "referencia", "docs": "referencia", "doc": "referencia",
    "documentacion": "referencia", "recursos": "referencia", "resources": "referencia", "reference": "referencia",
    "ejemplos": "ejemplos", "ejemplo": "ejemplos", "examples": "ejemplos", "example": "ejemplos",
    "pruebas": "pruebas", "tests": "pruebas", "test": "pruebas",
    "andamiaje": "andamiaje",
    "prompts": "prompts", "prompt": "prompts",
    "config": "config", "configs": "config", "configuracion": "config", "settings": "config", "ajustes": "config",
}
CONFIG = {".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf", ".env"}
DOCUMENTOS = {".md", ".txt", ".pdf", ".rst", ".doc", ".docx", ".odt", ".html"}

def _solo_nucleo(c: Path, escritos: dict[str, str], de_la_base: set[str], m_usuario: dict) -> None:
    """Modo «adaptar»: de la base solo queda el núcleo (y scripts/comun/); lo demás que puso la base y la persona no
    trajo (prompts/, config/…) se retira, y las piezas que ya trae se declaran tal cual."""
    for rel in sorted(de_la_base):
        if rel in base.NUCLEO or rel.startswith(esp.DESTINO_COMUN + "/") or rel in escritos:
            continue
        _borrar(c, rel)
        de_la_base.discard(rel)
    m = base.leer_manifiesto(c)
    ext = {k: v for k, v in base.extensiones_declaradas(m).items() if (c / k).exists()}
    piezas = [p for p, ruta in base.PIEZAS.items() if (c / ruta).exists()]
    declaradas = [p for p in (m_usuario.get("piezas") or []) if p in base.PIEZAS and (c / base.PIEZAS[p]).exists()]
    m["piezas"] = sorted(set(piezas) | set(declaradas), key=list(base.PIEZAS).index)
    if ext:
        m["extensiones"] = ext
    else:
        m.pop("extensiones", None)
    catalogo._escribir_manifiesto(c, m)


def _declarar_extensiones(c: Path, escritos: dict[str, str]) -> None:
    """Las carpetas y archivos de primer nivel que trajo la persona y no son núcleo ni pieza quedan declarados en
    «extensiones» (así el sistema valida sin moverlos ni borrarlos)."""
    m = base.leer_manifiesto(c)
    ext = base.extensiones_declaradas(m)
    nuevos = isinstance(m.get("extensiones"), list)   # una lista se guarda siempre como objeto
    for p in sorted(c.iterdir()):
        if p.name in base.RESERVADOS or p.name in {k.strip("/") for k in ext} or p.name.startswith(".") or base.IGNORAR.search(p.name):
            continue
        origen = sorted({o.split("/")[0] for d, o in escritos.items() if d.split("/")[0] == p.name})
        ext[p.name] = f"Importado tal cual ({', '.join(origen) or p.name}): revisa para qué sirve"
        nuevos = True
    if nuevos:
        m["extensiones"] = ext
        catalogo._escribir_manifiesto(c, m)


def _con_sufijo(rel: str, n: int = 2) -> str:
    p = Path(rel)
    m = re.match(r"^(.*)-(\d+)$", p.stem)
    raiz, n = (m.group(1), int(m.group(2)) + 1) if m else (p.stem, n)
    return (p.parent / f"{raiz}-{n}{p.suffix}").as_posix().removeprefix("./")


def _libre(dest: str, escritos: dict, c: Path) -> str:
    while dest in escritos or (c / dest).exists() and dest in escritos.values():
        dest = _con_sufijo(dest)
    while dest in escritos:
        dest = _con_sufijo(dest)
    return dest


def _es_texto(datos: bytes) -> bool:
    if b"\x00" in datos:
        return False
    try:
        datos.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True

from .importar_sha import _borrar  # noqa: E402

