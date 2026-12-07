"""Lossless import: adapts a zip, loose files, or a folder onto a complete governance system skeleton.

Only system junk (`__MACOSX/`, `.DS_Store`, `__pycache__/`, `*.pyc`, `.git/`) is ignored and reported.
Returns a summary of mapped, base-provided, preserved, merged, and renamed files.
"""
from __future__ import annotations

import base64
import io
import json
import re
import shutil  # noqa: F401
import stat
import tempfile  # noqa: F401
import unicodedata
import zipfile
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


class InvalidImport(ValueError):
    pass


def _is_safe_path(name: str) -> bool:
    parts = name.replace("\\", "/").strip("/").split("/")
    return bool(name) and not name.startswith(("/", "\\")) and ":" not in parts[0] and not any(p in ("", ".", "..") for p in parts)


def from_zip(data: bytes) -> dict[str, bytes]:
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise InvalidImport("el archivo no es un zip válido") from None
    files: dict[str, bytes] = {}
    total_bytes = 0
    with archive:
        for item in archive.infolist():
            if item.is_dir():
                continue
            if not _is_safe_path(item.filename):
                raise InvalidImport(f"ruta no aceptada en el zip: {item.filename!r}")
            if stat.S_ISLNK(item.external_attr >> 16):
                raise InvalidImport(f"enlace simbólico no aceptado: {item.filename!r}")
            if item.flag_bits & 0x1:
                raise InvalidImport(f"archivo cifrado: {item.filename!r}")
            total_bytes += item.file_size
            if total_bytes > MAX_TOTAL_BYTES:
                raise InvalidImport(f"demasiado grande al descomprimir (máximo {MAX_TOTAL_BYTES // (1024 * 1024)} MB)")
            files[item.filename.replace("\\", "/")] = archive.read(item)
    return files


def from_folder(path: Path) -> dict[str, bytes]:
    folder = Path(path).expanduser().resolve()
    if not folder.is_dir():
        raise InvalidImport(f"no existe la carpeta {folder}")
    files, total_bytes = {}, 0
    for file_path in sorted(folder.rglob("*")):
        if file_path.is_symlink() or not file_path.is_file():
            continue
        rel_path = file_path.relative_to(folder).as_posix()
        if JUNK_PATTERN.search(rel_path):
            continue
        total_bytes += file_path.stat().st_size
        if total_bytes > MAX_TOTAL_BYTES:
            raise InvalidImport(f"la carpeta es demasiado grande (máximo {MAX_TOTAL_BYTES // (1024 * 1024)} MB)")
        files[folder.name + "/" + rel_path] = file_path.read_bytes()
    return files


def from_file_list(files: list[dict]) -> dict[str, bytes]:
    """Convert panel payload `[{ruta, datos (base64)} | {ruta, contenido (text)}]` into `{path: bytes}`."""
    result = {}
    for item in files or []:
        rel_path = str(item.get("ruta") or item.get("nombre") or "").replace("\\", "/")
        if not _is_safe_path(rel_path):
            raise InvalidImport(f"ruta no aceptada: {rel_path!r}")
        if "datos" in item:
            try:
                result[rel_path] = base64.b64decode(str(item["datos"]), validate=True)
            except ValueError:
                raise InvalidImport(f"{rel_path}: datos base64 no válidos") from None
        else:
            result[rel_path] = str(item.get("contenido") or "").encode("utf-8")
    if sum(len(content) for content in result.values()) > MAX_TOTAL_BYTES:
        raise InvalidImport(f"demasiado grande (máximo {MAX_TOTAL_BYTES // (1024 * 1024)} MB)")
    return result


def _to_ascii_segment(part: str) -> str:
    cleaned = unicodedata.normalize("NFKD", part).encode("ascii", "ignore").decode()
    cleaned = re.sub(r"\s+", "-", cleaned.strip())
    cleaned = re.sub(r"[^A-Za-z0-9._+-]", "-", cleaned)
    cleaned = re.sub(r"-{2,}", "-", cleaned).strip("-")
    return cleaned or "archivo"


def slug(text: str) -> str:
    cleaned = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]+", "-", cleaned).strip("-")


def _strip_common_root(paths: dict[str, bytes]) -> tuple[dict[str, bytes], str]:
    top_levels = {path.split("/")[0] for path in paths}
    if len(top_levels) == 1 and all("/" in path for path in paths):
        (root_name,) = top_levels
        if root_name.lower() in FOLDER_MAP:
            return paths, ""
        return {path.split("/", 1)[1]: data for path, data in paths.items()}, root_name
    return paths, ""


def target_path_for(rel_path: str) -> tuple[str, str]:
    """Return `(target_path, reason)` for a sanitized imported file path."""
    parts = rel_path.split("/")
    filename = parts[-1]
    if rel_path == base.INTEGRIDAD or rel_path.startswith("scripts/uxyn/"):
        return f"importado/{rel_path}", "lo genera la construcción: se guarda aparte para no perderlo"
    if len(parts) == 1:
        if filename.lower() in CORE_ROOT_FILES:
            return CORE_ROOT_FILES[filename.lower()], "archivo del núcleo"
        suffix = Path(filename).suffix.lower()
        if "prompt" in filename.lower() or suffix == ".prompt":
            return f"prompts/{filename}", "prompt"
        if suffix in CONFIG_EXTENSIONS:
            return f"config/{filename}", "configuración"
        if suffix in DOCUMENT_EXTENSIONS:
            return f"referencia/{filename}", "documento de consulta"
        return rel_path, ""
    canonical = FOLDER_MAP.get(parts[0].lower())
    if canonical:
        mapped = "/".join([canonical, *parts[1:]])
        return mapped, ("" if mapped == rel_path else f"«{parts[0]}/» es «{canonical}/» en un sistema de gobernanza")
    return rel_path, ""


def _deep_merge(base_value, user_value):
    """Deep merge where dicts combine recursively and user values win for all other types."""
    if isinstance(base_value, dict) and isinstance(user_value, dict):
        merged = dict(base_value)
        for key, value in user_value.items():
            merged[key] = _deep_merge(base_value.get(key), value) if key in base_value else value
        return merged
    return user_value


def merge_manifest(base_manifest: dict, user_manifest: dict, system_id: str, title: str) -> tuple[dict, list[str]]:
    """Merge base and user manifests (user wins) while fixing `id`, `titulo`, and `manifiesto_formato`."""
    warnings: list[str] = []
    fixed = {"manifiesto_formato": base_manifest["manifiesto_formato"], "id": system_id, "titulo": title}
    for key in ("id", "titulo"):
        if key in user_manifest and user_manifest[key] != fixed[key]:
            warnings.append(f"sistema.uxyn.json: «{key}» era «{user_manifest[key]}»; queda «{fixed[key]}» (el del sistema creado)")
    merged = _deep_merge(base_manifest, {k: v for k, v in user_manifest.items() if k not in fixed and k != "piezas"})
    if not base.SEMVER.match(str(merged.get("version", ""))):
        merged["version"] = base_manifest["version"]
    merged.update(fixed)
    merged["activacion"] = list(dict.fromkeys([*(base_manifest.get("activacion") or []), *(user_manifest.get("activacion") or [])]))
    merged["piezas"] = sorted(
        set(base_manifest.get("piezas") or []) | {p for p in (user_manifest.get("piezas") or []) if p in base.PIEZAS},
        key=list(base.PIEZAS).index,
    )
    return {"manifiesto_formato": merged.pop("manifiesto_formato"), "id": merged.pop("id"), **merged}, warnings


def _extract_manifest(files: dict[str, bytes]) -> dict:
    raw = files.get(base.MANIFIESTO)
    if raw is None:
        return {}
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _title_from_id(system_id: str) -> str:
    text = system_id.replace("-", " ")
    return text[:1].upper() + text[1:]


IMPORT_MODES = ("auto", "crear", "adaptar")


def detect_mode(files: dict[str, bytes]) -> str:
    """Return `adaptar` if input already looks like a governance system, otherwise `crear`."""
    paths, _ = _strip_common_root({path: b"" for path in files})
    manifest = _extract_manifest({p: files[p] for p in files if p.split("/")[-1] == base.MANIFIESTO and p.count("/") <= 1})
    if isinstance(manifest, dict) and manifest.get("id"):
        return "adaptar"
    top_dirs = {path.split("/")[0].lower() for path in paths if "/" in path}
    if any(path.lower() == base.DESCRIPCION.lower() for path in paths) and top_dirs & {"proceso", "skills"}:
        return "adaptar"
    return "crear"


REDUNDANT_STARTER_PIECES = ("proceso", "skills", "ejemplos")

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
ImportacionInvalida = InvalidImport
MODOS = IMPORT_MODES
ARRANQUE_REDUNDANTE = REDUNDANT_STARTER_PIECES
_seguro = _is_safe_path
desde_zip = from_zip
desde_carpeta = from_folder
desde_lista = from_file_list
_ascii = _to_ascii_segment
_quitar_raiz_comun = _strip_common_root
destino_de = target_path_for
_fusionar = _deep_merge
fusionar_manifiesto = merge_manifest
_manifiesto_de = _extract_manifest
_titulo_de = _title_from_id
detectar_modo = detect_mode

from .importer_sha import _sha, preservacion, importar, _borrar, _retirar_arranque  # noqa: E402, F401
from .importer_single import _solo_nucleo, _declarar_extensiones, _con_sufijo, _libre, _es_texto  # noqa: E402, F401

