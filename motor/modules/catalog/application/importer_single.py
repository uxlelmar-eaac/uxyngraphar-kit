"""Lossless import: adapts a zip, loose files, or a folder onto a complete governance system skeleton.

First creates the default skeleton (`catalog.create_system`: core files, `prompts/`, `config/`, and
starter pieces), then overlays the user's files:
  - recognized files move to their target locations (`readme.uxyn.md`, `limites.uxyn.md`, `docs/` ->
    `referencia/`, `templates/` -> `plantillas/`, loose prompts -> `prompts/`, configs -> `config/`);
  - `sistema.uxyn.json` and colliding JSON files under `config/` are merged with user values winning;
  - everything else is preserved at its relative path (sanitized to ASCII without spaces if needed),
    including binaries;
  - build-generated files (`integridad.uxyn.json`, `scripts/uxyn/`) are saved under `importado/`.
"""
from __future__ import annotations

import base64  # noqa: F401
import io  # noqa: F401
import json  # noqa: F401
import re
import shutil  # noqa: F401
import stat  # noqa: F401
import tempfile  # noqa: F401
import unicodedata  # noqa: F401
import zipfile  # noqa: F401
from pathlib import Path

import catalog
import entry
import naming
import specification as spec

base = spec.base

MAX_FILES = 400
MAX_TOTAL_BYTES = 20 * 1024 * 1024
HIDDEN_PREFIX = ".importando-"
JUNK_PATTERN = re.compile(
    r"(?:^|/)(?:__MACOSX|\.git|__pycache__|node_modules)(?:/|$)|(?:^|/)(?:\.DS_Store|Thumbs\.db|desktop\.ini)$|\.pyc$"
)
CORE_ROOT_FILES = {name.lower(): name for name in (*base.NUCLEO, "CHANGELOG.md", "HERRAMIENTAS.md", "COMPONENTES.md")}
FOLDER_MAP = {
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
CONFIG_EXTENSIONS = {".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf", ".env"}
DOCUMENT_EXTENSIONS = {".md", ".txt", ".pdf", ".rst", ".doc", ".docx", ".odt", ".html"}


def _keep_core_only(
    folder: Path,
    written: dict[str, str],
    from_base: set[str],
    user_manifest: dict,
) -> None:
    """Adapt mode: keep only core files (and `scripts/uxyn/`) from `_base`; remove unused starter
    files and declare the pieces actually present."""
    for rel_path in sorted(from_base):
        if rel_path in base.NUCLEO or rel_path.startswith(spec.DESTINO_COMUN + "/") or rel_path in written:
            continue
        _borrar(folder, rel_path)
        from_base.discard(rel_path)
    manifest = base.leer_manifiesto(folder)
    extensions = {k: v for k, v in base.extensiones_declaradas(manifest).items() if (folder / k).exists()}
    present_pieces = [piece for piece, path in base.PIEZAS.items() if (folder / path).exists()]
    declared_pieces = [
        piece for piece in (user_manifest.get("piezas") or [])
        if piece in base.PIEZAS and (folder / base.PIEZAS[piece]).exists()
    ]
    manifest["piezas"] = sorted(set(present_pieces) | set(declared_pieces), key=list(base.PIEZAS).index)
    if extensions:
        manifest["extensiones"] = extensions
    else:
        manifest.pop("extensiones", None)
    catalog._write_manifest(folder, manifest)


def _declare_extensions(folder: Path, written: dict[str, str]) -> None:
    """Declare top-level user files/folders that are neither core nor standard pieces under `extensiones`."""
    manifest = base.leer_manifiesto(folder)
    extensions = base.extensiones_declaradas(manifest)
    changed = isinstance(manifest.get("extensiones"), list)  # normalize legacy list format to dict
    for item in sorted(folder.iterdir()):
        if (
            item.name in base.RESERVADOS
            or item.name in {k.strip("/") for k in extensions}
            or item.name.startswith(".")
            or base.IGNORAR.search(item.name)
        ):
            continue
        sources = sorted({src.split("/")[0] for dst, src in written.items() if dst.split("/")[0] == item.name})
        extensions[item.name] = f"Importado tal cual ({', '.join(sources) or item.name}): revisa para qué sirve"
        changed = True
    if changed:
        manifest["extensiones"] = extensions
        catalog._write_manifest(folder, manifest)


def _with_suffix(rel_path: str, index: int = 2) -> str:
    path = Path(rel_path)
    match = re.match(r"^(.*)-(\d+)$", path.stem)
    stem, next_index = (match.group(1), int(match.group(2)) + 1) if match else (path.stem, index)
    return (path.parent / f"{stem}-{next_index}{path.suffix}").as_posix().removeprefix("./")


def _find_free_path(dest: str, written: dict, folder: Path) -> str:
    while dest in written or (folder / dest).exists() and dest in written.values():
        dest = _with_suffix(dest)
    while dest in written:
        dest = _with_suffix(dest)
    return dest


def _is_text(data: bytes) -> bool:
    if b"\x00" in data:
        return False
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


# 1.x compatibility aliases
catalogo = catalog
entrada = entry
esp = spec
nomenclatura = naming
MAX_ARCHIVOS = MAX_FILES
MAX_BYTES_TOTAL = MAX_TOTAL_BYTES
OCULTA = HIDDEN_PREFIX
BASURA = JUNK_PATTERN
NUCLEO_RAIZ = CORE_ROOT_FILES
CARPETAS = FOLDER_MAP
CONFIG = CONFIG_EXTENSIONS
DOCUMENTOS = DOCUMENT_EXTENSIONS
_solo_nucleo = _keep_core_only
_declarar_extensiones = _declare_extensions
_con_sufijo = _with_suffix
_libre = _find_free_path
_es_texto = _is_text

from .importer_sha import _borrar  # noqa: E402, F401

