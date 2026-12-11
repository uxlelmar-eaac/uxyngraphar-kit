"""Governance system artifact: the reproducible zip uploaded to, stored on, and downloaded from the server.

An artifact bundles a built system (source + `_base/scripts/uxyn/` + `integridad.uxyn.json`) inside
a root `<id>/` folder in a reproducible zip: identical contents produce an identical digest (fixed
timestamp, deterministic ordering, fixed permissions). The server stores the zip verbatim and
publishes its sha256; the engine verifies it on download.
"""

from __future__ import annotations

import hashlib
import io
import json
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path

import catalog
import specification as spec

base = spec.base

FIXED_TIMESTAMP = (1980, 1, 1, 0, 0, 0)
MAX_FILES = 2000
MAX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024  # 50 MB total
MAX_COMPRESSION_RATIO = 200                # >200x expansion ratio is suspicious
DEFAULT_PUBLISHER = "uxyngraphar"


class InvalidArtifact(ValueError):
    """The zip is not a valid governance system artifact."""


def archive_name(system_id: str, version: str) -> str:
    return f"{system_id}-{version}.zip"


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def pack_folder(built_dir: Path, destination: Path) -> Path:
    """Create a reproducible zip from an already-built `<id>/` folder with `integridad.uxyn.json`."""
    built_dir = Path(built_dir)
    errors = spec.validar_sistema(built_dir, construido=True)
    if errors:
        raise InvalidArtifact(f"{built_dir.name}: la construcción no valida:\n" + "\n".join(f"  - {e}" for e in errors))
    manifest = base.leer_manifiesto(built_dir)
    Path(destination).mkdir(parents=True, exist_ok=True)
    output_path = Path(destination) / archive_name(manifest["id"], manifest["version"])
    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for file_path in sorted(item for item in built_dir.rglob("*") if item.is_file()):
            rel_path = file_path.relative_to(built_dir).as_posix()
            if base.IGNORAR.search(rel_path):
                continue
            info = zipfile.ZipInfo(f"{manifest['id']}/{rel_path}", FIXED_TIMESTAMP)
            info.external_attr = (0o755 if file_path.suffix == ".py" else 0o644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, file_path.read_bytes())
    return output_path


def pack_system(system_id: str, destination: Path, catalog_root: Path | None = None) -> Path:
    """Build `system_id` from the local catalog and write `<id>-<version>.zip` into `destination`."""
    with tempfile.TemporaryDirectory(prefix="uxy-artifact-") as tmp:
        return pack_folder(catalog.construir(system_id, Path(tmp), catalog_root), destination)


def _validate_entries(archive: zipfile.ZipFile) -> str:
    """Validate zip entries and return the single root folder name (the system id)."""
    entries = archive.infolist()
    if not entries:
        raise InvalidArtifact("zip vacío")
    if len(entries) > MAX_FILES:
        raise InvalidArtifact(f"demasiados archivos ({len(entries)} > {MAX_FILES})")
    roots: set[str] = set()
    total_bytes = 0
    for entry in entries:
        name = entry.filename
        if not name.isascii() or " " in name or "\\" in name or name.startswith("/") or ":" in name:
            raise InvalidArtifact(f"nombre no aceptado: {name!r}")
        parts = name.rstrip("/").split("/")
        if any(part in ("", ".", "..") for part in parts):
            raise InvalidArtifact(f"ruta no aceptada: {name!r}")
        if stat.S_ISLNK(entry.external_attr >> 16):
            raise InvalidArtifact(f"enlace simbólico no aceptado: {name!r}")
        if entry.flag_bits & 0x1:
            raise InvalidArtifact(f"archivo cifrado: {name!r}")
        total_bytes += entry.file_size
        if (
            entry.compress_size
            and entry.file_size / entry.compress_size > MAX_COMPRESSION_RATIO
            and entry.file_size > 1024 * 1024
        ):
            raise InvalidArtifact(f"compresión sospechosa: {name!r}")
        roots.add(parts[0])
    if total_bytes > MAX_UNCOMPRESSED_BYTES:
        raise InvalidArtifact(f"demasiado grande al descomprimir ({total_bytes} bytes)")
    if len(roots) != 1:
        raise InvalidArtifact(f"debe tener una sola carpeta raíz <id>/ (tiene {', '.join(sorted(roots))})")
    (root_id,) = roots
    if not base.ID_VALIDO.match(root_id) or all(entry.filename == root_id + "/" for entry in entries):
        raise InvalidArtifact(f"carpeta raíz inválida «{root_id}»")
    return root_id


def read_artifact(data: bytes | Path) -> tuple[str, dict]:
    """Return `(id, manifest)` from an artifact without extracting it to disk (validates entries)."""
    source = io.BytesIO(data) if isinstance(data, (bytes, bytearray)) else data
    try:
        with zipfile.ZipFile(source) as archive:
            root_id = _validate_entries(archive)
            try:
                manifest = json.loads(archive.read(f"{root_id}/{base.MANIFIESTO}").decode("utf-8"))
            except KeyError:
                raise InvalidArtifact(f"falta {root_id}/{base.MANIFIESTO}") from None
    except zipfile.BadZipFile as exc:
        raise InvalidArtifact(f"no es un zip: {exc}") from None
    if not isinstance(manifest, dict) or manifest.get("id") != root_id:
        raise InvalidArtifact(f"el id del manifiesto no coincide con la carpeta raíz «{root_id}»")
    return root_id, manifest


def unpack_artifact(zip_path: Path, destination: Path) -> Path:
    """Extract the artifact into `destination/<id>/` (must not exist) and validate as built system."""
    system_id, _ = read_artifact(Path(zip_path))
    output_dir = Path(destination) / system_id
    if output_dir.exists():
        raise FileExistsError(f"ya existe {output_dir}")
    Path(destination).mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination, prefix=".unpacking-") as tmp:
        with zipfile.ZipFile(zip_path) as archive:
            for entry in archive.infolist():
                if entry.is_dir():
                    continue
                target_path = Path(tmp) / entry.filename
                target_path.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(entry) as src, open(target_path, "wb") as dst:
                    shutil.copyfileobj(src, dst)
        errors = spec.validar_sistema(Path(tmp) / system_id, construido=True)
        if errors:
            raise InvalidArtifact(f"{system_id}: el artefacto no valida: {'; '.join(errors)}")
        (Path(tmp) / system_id).rename(output_dir)
    return output_dir


def index_entry(folder: Path, sha256: str = "", size: int = 0) -> dict:
    """Return the metadata the server indexes for a built system (shown in marketplace search)."""
    manifest = base.leer_manifiesto(folder)
    return {
        "editor": manifest.get("editor", DEFAULT_PUBLISHER),
        "id": manifest["id"],
        "version": manifest["version"],
        "titulo": manifest.get("titulo", ""),
        "descripcion": manifest.get("descripcion", ""),
        "familia": manifest.get("familia", ""),
        "motor": manifest.get("motor", ""),
        "idioma": manifest.get("idioma", "es"),
        "licencia": manifest.get("licencia", "CC-BY-4.0"),
        "etiquetas": manifest.get("etiquetas", []),
        "problemas": sorted(base.ids_problemas(manifest)),
        "piezas": manifest.get("piezas", []),
        "protocolo": manifest.get("manifiesto_formato"),
        "sha256": sha256,
        "tamano": size,
    }


# 1.x compatibility aliases
esp = spec
FECHA_FIJA = FIXED_TIMESTAMP
MAX_ARCHIVOS = MAX_FILES
MAX_DESCOMPRIMIDO = MAX_UNCOMPRESSED_BYTES
MAX_RATIO = MAX_COMPRESSION_RATIO
EDITOR_POR_DEFECTO = DEFAULT_PUBLISHER
ArtefactoInvalido = InvalidArtifact
nombre = archive_name
sha256_de = sha256_of
empaquetar_carpeta = pack_folder
empaquetar = pack_system
leer = read_artifact
desempaquetar = unpack_artifact


def ficha(carpeta: Path, sha256: str = "", tamano: int = 0) -> dict:
    return index_entry(carpeta, sha256=sha256, size=tamano)
