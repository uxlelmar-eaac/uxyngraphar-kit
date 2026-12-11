"""Catalog file operations, extension normalization, versioning, shared sync, and system building."""

from __future__ import annotations

import base64
import json
import shutil
from pathlib import Path

import entry
import specification as spec

base = spec.base
VERSION_LEVELS = ("mayor", "menor", "parche")

# Controlled circular import: catalog.py imports this module at the bottom after defining these symbols.
from .catalog import (  # noqa: E402
    DEFAULT_VERSION_NOTE,
    IMAGE_MIME_TYPES,
    MAX_BINARY_PREVIEW_BYTES,
    _systems,
    _write_manifest,
    system_dir,
)


def normalize_extensions(folder: Path) -> bool:
    """Normalize `extensiones` to a dict and register undeclared top-level entries with a provisional note."""
    import pieces
    try:
        manifest = base.leer_manifiesto(folder)
    except (OSError, ValueError):
        return False
    raw_value = manifest.get("extensiones")
    if raw_value is not None and not isinstance(raw_value, (dict, list)):
        return False
    extensions = base.extensiones_declaradas(manifest)
    for name in pieces.sin_declarar(folder, {**manifest, "extensiones": extensions}):
        if base._nombre_extension(name):
            extensions[name] = base.EXTENSION_PROVISIONAL
    updated = extensions or None
    if (raw_value if raw_value not in ({}, []) else None) == updated:
        return False
    if updated:
        manifest["extensiones"] = updated
    else:
        manifest.pop("extensiones", None)
    _write_manifest(folder, manifest)
    return True


def index_system(system_id: str, root: Path | None = None) -> bool:
    """Normalize `extensiones` and regenerate the README entry block and `permisos.uxyn.md`."""
    folder = system_dir(system_id, root)
    changed = normalize_extensions(folder)
    return entry.update_entry(folder) or changed


def declare_extension(system_id: str, name: str, purpose: str, root: Path | None = None) -> list[str]:
    """Declare or update a top-level custom folder/file under `extensiones` without touching disk."""
    folder = system_dir(system_id, root)
    name = (name or "").strip().strip("/")
    purpose = " ".join((purpose or "").split())
    if not base._nombre_extension(name):
        raise ValueError(f"«{name}»: tiene que ser una carpeta o archivo de primer nivel, en kebab-case ASCII, que no sea del núcleo ni una pieza estándar")
    if not (folder / name).exists():
        raise ValueError(f"«{name}» no existe en el sistema; solo se declaran carpetas o archivos que ya están")
    if not purpose:
        raise ValueError("falta la frase de para qué sirve")
    manifest = base.leer_manifiesto(folder)
    extensions = {k: v for k, v in base.extensiones_declaradas(manifest).items() if k.strip("/") != name}
    extensions[name] = purpose
    manifest["extensiones"] = extensions
    _write_manifest(folder, manifest)
    entry.update_entry(folder)
    return spec.validate_system(folder)


def completeness(system_id: str, root: Path | None = None) -> dict:
    import pieces
    folder = system_dir(system_id, root)
    return pieces.completitud(folder, base.leer_manifiesto(folder))


def _safe_path(system_id: str, rel_path: str, root: Path | None) -> Path:
    folder = system_dir(system_id, root).resolve()
    target = (folder / rel_path).resolve()
    if folder not in target.parents or base.IGNORAR.search(rel_path) or rel_path == base.INTEGRIDAD:
        raise ValueError(f"ruta fuera del sistema o reservada: {rel_path}")
    return target


def list_files(system_id: str, root: Path | None = None) -> list[str]:
    return base.archivos_del_sistema(system_dir(system_id, root))


def read_file(system_id: str, rel_path: str, root: Path | None = None) -> str:
    return _safe_path(system_id, rel_path, root).read_text(encoding="utf-8")


def _path_in_system(system_folder: Path, rel_path: str) -> Path:
    folder = Path(system_folder).resolve()
    target = (folder / rel_path).resolve()
    if folder not in target.parents and target != folder:
        raise ValueError(f"ruta fuera del sistema: {rel_path}")
    if base.IGNORAR.search(rel_path) or rel_path == base.INTEGRIDAD:
        raise ValueError(f"ruta reservada: {rel_path}")
    if not target.is_file():
        raise FileNotFoundError(rel_path)
    return target


def open_in_folder(system_folder: Path, rel_path: str) -> dict:
    """Open a file from a resolved system folder as UTF-8 text or a read-only binary preview."""
    path = _path_in_system(system_folder, rel_path)
    data = path.read_bytes()
    if b"\x00" not in data:
        try:
            return {"contenido": data.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")}
        except UnicodeDecodeError:
            pass
    mime = IMAGE_MIME_TYPES.get(path.suffix.lower(), "application/octet-stream")
    result: dict = {"binario": True, "tamano": len(data), "tipo": mime}
    if mime.startswith("image/") and mime != "image/svg+xml" and len(data) <= MAX_BINARY_PREVIEW_BYTES:
        result["datos"] = base64.b64encode(data).decode("ascii")
    return result


def clock_in_folder(system_folder: Path) -> dict:
    """Return file mtimes in `system_folder` for lightweight live panel polling."""
    folder = Path(system_folder)
    file_mtimes = {}
    for rel_path in base.archivos_del_sistema(folder):
        try:
            file_mtimes[rel_path] = (folder / rel_path).stat().st_mtime_ns
        except OSError:
            continue
    try:
        root_mtime = folder.stat().st_mtime_ns
    except OSError:
        root_mtime = 0
    return {"archivos": file_mtimes, "raiz_mtime": root_mtime}


def clock(system_id: str, root: Path | None = None) -> dict:
    return clock_in_folder(system_dir(system_id, root))


def open_file(system_id: str, rel_path: str, root: Path | None = None) -> dict:
    """Return editor payload for a catalog file (UTF-8 text or read-only binary preview)."""
    return open_in_folder(system_dir(system_id, root), rel_path)


def save_file(system_id: str, rel_path: str, content: str, root: Path | None = None) -> list[str]:
    """Write a file into the catalog system and return the resulting validation errors."""
    target = _safe_path(system_id, rel_path, root)
    if not rel_path.isascii() or " " in rel_path:
        raise ValueError("nombre de archivo: ASCII y sin espacios (kebab-case, p. ej. «docs/notas-de-reunion.md»)")
    if target.name == base.MANIFIESTO:
        errors = base.validar_manifiesto(json.loads(content))
        if errors:
            return [f"no guardado: {err}" for err in errors]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    if target.name == base.MANIFIESTO and target.parent == system_dir(system_id, root).resolve():
        entry.update_entry(system_dir(system_id, root))
    return spec.validate_system(system_dir(system_id, root))


def delete_file(system_id: str, rel_path: str, root: Path | None = None) -> None:
    target = _safe_path(system_id, rel_path, root)
    if _is_protected(system_id, target, root):
        raise ValueError(f"{target.name} es obligatorio")
    target.unlink()


def _is_protected(system_id: str, target: Path, root: Path | None) -> bool:
    return target.name in (base.MANIFIESTO, *spec.REQUIRED_CORE_FILES) and target.parent == system_dir(system_id, root).resolve()


def rename_file(system_id: str, src_rel: str, dst_rel: str, root: Path | None = None) -> list[str]:
    """Rename or move a file or entire subfolder inside a system without overwriting existing paths."""
    src_rel, dst_rel = str(src_rel).strip().strip("/"), str(dst_rel).strip().strip("/")
    if not src_rel or not dst_rel or src_rel == dst_rel:
        raise ValueError("indica la ruta actual y la nueva")
    if not dst_rel.isascii() or " " in dst_rel:
        raise ValueError("nombre de archivo: ASCII y sin espacios (kebab-case, p. ej. «docs/notas-de-reunion.md»)")
    source = _safe_path(system_id, src_rel, root)
    _safe_path(system_id, dst_rel, root)
    all_files = list_files(system_id, root)
    if source.is_file():
        pairs = [(src_rel, dst_rel)]
    else:
        pairs = [(path, dst_rel + path[len(src_rel):]) for path in all_files if path.startswith(src_rel + "/")]
        if not pairs:
            raise FileNotFoundError(f"no existe {src_rel} en el sistema")
    for old_rel, new_rel in pairs:
        if _is_protected(system_id, _safe_path(system_id, old_rel, root), root):
            raise ValueError(f"{old_rel} es obligatorio: no se mueve ni se renombra")
        if new_rel in all_files or _safe_path(system_id, new_rel, root).exists():
            raise FileExistsError(f"ya existe {new_rel}")
    for old_rel, new_rel in pairs:
        target = _safe_path(system_id, new_rel, root)
        target.parent.mkdir(parents=True, exist_ok=True)
        _safe_path(system_id, old_rel, root).rename(target)
    folder = system_dir(system_id, root).resolve()
    for parent in sorted({_safe_path(system_id, old_rel, root).parent for old_rel, _ in pairs}, key=lambda p: len(p.parts), reverse=True):
        current = parent
        while current != folder and current.is_dir() and not any(current.iterdir()):
            current.rmdir()
            current = current.parent
    return [new_rel for _, new_rel in pairs]


def delete_system_folder(system_id: str, rel_path: str, root: Path | None = None) -> list[str]:
    """Delete all files inside a non-protected subfolder of a system and return deleted paths."""
    rel_path = str(rel_path).strip().strip("/")
    _safe_path(system_id, rel_path, root)
    inside = [path for path in list_files(system_id, root) if path.startswith(rel_path + "/")]
    if not inside:
        raise FileNotFoundError(f"no existe la carpeta {rel_path} en el sistema")
    for path in inside:
        if _is_protected(system_id, _safe_path(system_id, path, root), root):
            raise ValueError(f"{path} es obligatorio")
    for path in inside:
        _safe_path(system_id, path, root).unlink()
    folder = _safe_path(system_id, rel_path, root)
    if folder.is_dir():
        shutil.rmtree(folder, ignore_errors=True)
    return inside


def record_changelog_version(folder: Path, version: str, note: str = "") -> bool:
    """Prepend a `## <version>` entry to `CHANGELOG.md` if present and not already recorded."""
    changelog = folder / "CHANGELOG.md"
    if not changelog.is_file():
        return False
    text = changelog.read_text(encoding="utf-8")
    if any(line.strip() == f"## {version}" for line in text.splitlines()):
        return False
    block = f"## {version}\n\n- {(note or '').strip() or DEFAULT_VERSION_NOTE}\n\n"
    idx = text.find("\n## ")
    updated = text[:idx + 1] + block + text[idx + 1:] if idx >= 0 else text.rstrip("\n") + "\n\n" + block.rstrip("\n") + "\n"
    changelog.write_text(updated, encoding="utf-8")
    return True


def bump_version(system_id: str, level: str, root: Path | None = None, note: str = "") -> str:
    """Bump a system's semantic version (`mayor`, `menor`, `parche`) and update `CHANGELOG.md`."""
    if level not in VERSION_LEVELS:
        raise ValueError(f"nivel: {', '.join(VERSION_LEVELS)}")
    folder = system_dir(system_id, root)
    manifest = base.leer_manifiesto(folder)
    major, minor, patch = spec.version_tuple(manifest["version"])
    next_ver = {"mayor": (major + 1, 0, 0), "menor": (major, minor + 1, 0), "parche": (major, minor, patch + 1)}[level]
    manifest["version"] = ".".join(map(str, next_ver))
    (folder / base.MANIFIESTO).write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    record_changelog_version(folder, manifest["version"], note)
    return manifest["version"]


def sync_shared(root: Path | None = None) -> list[str]:
    """Copy `_base/scripts/uxyn/` into each local catalog system and return ids that changed."""
    changed = []
    for system_id, (folder, _) in _systems(root).items():
        target = folder / spec.SHARED_DEST
        before = {p.name: base.sha256(p) for p in target.glob("*.py")} if target.is_dir() else {}
        after = {p.name: base.sha256(p) for p in spec.SHARED_DIR.glob("*.py")}
        if before != after:
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(spec.SHARED_DIR, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            changed.append(system_id)
    return changed


def build_system(system_id: str, destination: Path, root: Path | None = None) -> Path:
    """Build `system_id` into `destination/<id>/` with `_base/scripts/uxyn/` and `integridad.uxyn.json`."""
    source = system_dir(system_id, root)
    errors = spec.validate_system(source)
    if errors:
        raise ValueError(f"{system_id}: el catálogo no valida:\n" + "\n".join(f"  - {e}" for e in errors))
    output = Path(destination) / system_id
    if output.exists():
        shutil.rmtree(output)

    def ignore_fn(current_dir: str, names: list[str]) -> set[str]:
        ignored = set(shutil.ignore_patterns("__pycache__", "*.pyc")(current_dir, names))
        if Path(current_dir).resolve() == (source / base.SCRIPTS).resolve():
            ignored.update({"uxyn", "comun"})
        return ignored

    shutil.copytree(source, output, ignore=ignore_fn)
    scripts_target = output / spec.SHARED_DEST
    if scripts_target.exists():
        shutil.rmtree(scripts_target)
    shutil.copytree(spec.SHARED_DIR, scripts_target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (output / base.INTEGRIDAD).write_text(
        json.dumps(base.calcular_integridad(output), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    errors = spec.validate_system(output, built=True)
    if errors:
        raise ValueError(f"{system_id}: la construcción no valida:\n" + "\n".join(f"  - {e}" for e in errors))
    return output


# 1.x compatibility aliases
normalizar_extensiones, indice_sistema, declarar_extension = normalize_extensions, index_system, declare_extension
completitud, _ruta_segura, archivos, leer_archivo = completeness, _safe_path, list_files, read_file
abrir_en, reloj_en, reloj, abrir_archivo = open_in_folder, clock_in_folder, clock, open_file
guardar_archivo, borrar_archivo, _protegido = save_file, delete_file, _is_protected
renombrar_archivo, borrar_carpeta_de_sistema = rename_file, delete_system_folder
anotar_version, sincronizar_comun, construir = record_changelog_version, sync_shared, build_system


def versionar(pid: str, nivel: str, raiz: Path | None = None, nota: str = "") -> str:
    return bump_version(pid, nivel, root=raiz, note=nota)

