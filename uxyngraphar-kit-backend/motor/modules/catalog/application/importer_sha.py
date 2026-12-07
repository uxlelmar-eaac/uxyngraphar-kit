"""Lossless import execution and SHA-256 preservation verification."""
from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from pathlib import Path

import catalog
import entry
import naming
import specification as spec

base = spec.base


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def preservation_report(
    originals: dict[str, bytes],
    dest_by_origin: dict[str, str],
    folder: Path,
    merged_paths: set[str],
    regenerated_paths: set[str],
) -> dict:
    """Return a byte-for-byte SHA-256 preservation report for every imported user file."""
    rows = []
    for origin, data in sorted(originals.items()):
        dest = dest_by_origin.get(origin)
        target_path = folder / dest if dest else None
        dest_sha = _sha256_bytes(target_path.read_bytes()) if target_path and target_path.is_file() else None
        origin_sha = _sha256_bytes(data)
        if dest_sha == origin_sha:
            status = "identico"
        elif dest in merged_paths:
            status = "fusionado"
        elif dest in regenerated_paths:
            status = "bloque_regenerado"
        elif dest_sha is None:
            status = "perdido"
        else:
            status = "cambiado"
        rows.append({"origen": origin, "destino": dest, "sha256_origen": origin_sha, "sha256_destino": dest_sha, "estado": status})
    total = len(rows)
    preserved = sum(1 for row in rows if row["estado"] != "perdido")
    identical = sum(1 for row in rows if row["estado"] == "identico")
    origin_bytes = sum(len(content) for content in originals.values())
    return {
        "total": total, "conservados": preserved, "identicos": identical,
        "perdidos": [row["origen"] for row in rows if row["estado"] == "perdido"],
        "bytes_origen": origin_bytes, "archivos": rows,
        "resumen": f"{preserved}/{total} archivos conservados ({identical} idénticos byte a byte)",
    }


def import_system(
    files: dict[str, bytes],
    system_id: str = "",
    title: str = "",
    description: str = "",
    family: str = "",
    root: Path | None = None,
    apply: bool = True,
    source_name: str = "",
    mode: str = "auto",
) -> dict:
    """Create or adapt a governance system from `{path: bytes}` without discarding any user file.

    When `apply=False`, performs a dry run and returns the exact preview summary without mutating the catalog.
    """
    if mode not in IMPORT_MODES:
        raise InvalidImport(f"modo: uno de {', '.join(IMPORT_MODES)}")
    if not files:
        raise InvalidImport("no hay archivos que importar")
    ignored = sorted(path for path in files if JUNK_PATTERN.search(path))
    files = {path: data for path, data in files.items() if not JUNK_PATTERN.search(path)}
    if not files:
        raise InvalidImport("solo había archivos de sistema (.DS_Store, __MACOSX…): nada que importar")
    if len(files) > MAX_FILES:
        raise InvalidImport(f"demasiados archivos ({len(files)}; máximo {MAX_FILES})")
    if mode == "auto":
        mode = detect_mode(files)
    files, common_root = _strip_common_root(files)
    root_prefix = f"{common_root}/" if common_root else ""
    renamed = []
    sanitized: dict[str, bytes] = {}
    origin_by_clean: dict[str, str] = {}
    for rel_path, data in sorted(files.items()):
        clean_path = "/".join(_to_ascii_segment(part) for part in rel_path.split("/"))
        if clean_path != rel_path:
            renamed.append({"de": rel_path, "a": clean_path})
        while clean_path in sanitized:
            clean_path = _with_suffix(clean_path)
        sanitized[clean_path] = data
        origin_by_clean[clean_path] = root_prefix + rel_path
    user_manifest = _extract_manifest(sanitized)
    system_id = (
        system_id or str(user_manifest.get("id") or "") or slug(str(user_manifest.get("titulo") or ""))
        or slug(Path(source_name).stem if source_name else "") or slug(common_root)
    ).strip()
    if not system_id:
        raise InvalidImport("indica el identificador del sistema")
    if not title:
        candidate = str(user_manifest.get("titulo") or "")
        title = candidate if candidate and not naming.title_issues(system_id, candidate) else _title_from_id(system_id)
    if not family:
        own_family = str(user_manifest.get("familia") or "")
        family = own_family if own_family in naming.STANDARD["familias"] else "proceso"
    description = description or str(user_manifest.get("descripcion") or "") or title

    destination = catalog.catalog_dir(root) / system_id
    if destination.exists():
        raise FileExistsError(f"ya existe un sistema «{system_id}» en tu catálogo: elige otro identificador")
    catalog.catalog_dir(root).mkdir(parents=True, exist_ok=True)
    temp_dir = Path(tempfile.mkdtemp(prefix=HIDDEN_PREFIX, dir=catalog.catalog_dir(root)))
    try:
        folder = catalog.create_system(
            system_id, title, description, root=temp_dir, family=family,
            pieces=[] if mode == "adaptar" else None,
        )
        from_base = set(base.archivos_del_sistema(folder))
        base_manifest = base.leer_manifiesto(folder)
        written: dict[str, str] = {}
        mapped: list[dict] = []
        preserved: list[dict] = []
        merged: list[dict] = []
        warnings: list[str] = []
        for rel_path, data in sanitized.items():
            if rel_path == base.MANIFIESTO:
                continue
            dest, reason = target_path_for(rel_path)
            if dest in written:
                dest = _find_free_path(dest, written, folder)
            target_path = folder / dest
            if dest in from_base and dest.startswith("config/") and dest.endswith(".json"):
                try:
                    current_json = json.loads(target_path.read_text(encoding="utf-8"))
                    user_json = json.loads(data.decode("utf-8"))
                    if isinstance(current_json, dict) and isinstance(user_json, dict):
                        combined = _deep_merge(current_json, user_json)
                        if combined == user_json:
                            target_path.write_bytes(data)
                        else:
                            target_path.write_text(json.dumps(combined, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
                        from_base.discard(dest)
                        written[dest] = rel_path
                        merged.append({"de": rel_path, "a": dest, "motivo": "JSON fusionado con el de la base: tus valores mandan"})
                        continue
                except (UnicodeDecodeError, ValueError):
                    pass
            replaces_base = dest in from_base
            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_bytes(data)
            from_base.discard(dest)
            written[dest] = rel_path
            if replaces_base:
                reason = (reason + "; " if reason else "") + "sustituye la versión de arranque de la base"
            (mapped if reason or dest != rel_path else preserved).append({"de": rel_path, "a": dest, "motivo": reason})
        if base.MANIFIESTO in sanitized:
            if user_manifest:
                merged_manifest, merge_warnings = merge_manifest(base_manifest, user_manifest, system_id, title)
                warnings += merge_warnings
                manifest_errors = base.validar_manifiesto(merged_manifest)
                if manifest_errors:
                    fallback = _find_free_path("config/sistema.importado.json", written, folder)
                    (folder / fallback).parent.mkdir(parents=True, exist_ok=True)
                    (folder / fallback).write_bytes(sanitized[base.MANIFIESTO])
                    preserved.append({"de": base.MANIFIESTO, "a": fallback, "motivo": "no encaja en el formato del manifiesto: guardado tal cual"})
                    warnings.append(f"sistema.uxyn.json no se pudo fusionar ({'; '.join(manifest_errors[:3])}): el original está en {fallback}")
                else:
                    catalog._write_manifest(folder, merged_manifest)
                    merged.append({"de": base.MANIFIESTO, "a": base.MANIFIESTO, "motivo": "manifiesto fusionado con el de la base: tus valores mandan"})
            else:
                fallback = _find_free_path("config/sistema.importado.json", written, folder)
                (folder / fallback).parent.mkdir(parents=True, exist_ok=True)
                (folder / fallback).write_bytes(sanitized[base.MANIFIESTO])
                preserved.append({"de": base.MANIFIESTO, "a": fallback, "motivo": "no es un JSON válido: guardado tal cual"})
            from_base.discard(base.MANIFIESTO)
        if mode == "adaptar":
            _keep_core_only(folder, written, from_base, user_manifest)
        else:
            _prune_redundant_starter(folder, written, from_base)
        _declare_extensions(folder, written)
        blocks_before = {name: (folder / name).read_bytes() for name in (base.ENTRADA, base.PERMISOS) if (folder / name).is_file()}
        try:
            entry.update_entry(folder)
        except (OSError, ValueError, KeyError) as exc:
            warnings.append(f"no se pudo regenerar el bloque de entrada: {exc}")
        regenerated = {name for name, prev in blocks_before.items() if (folder / name).is_file() and (folder / name).read_bytes() != prev}
        dest_by_origin = {origin_by_clean[orig]: dst for dst, orig in written.items()}
        if base.MANIFIESTO in sanitized:
            dest_by_origin[origin_by_clean[base.MANIFIESTO]] = next(
                (item["a"] for item in preserved if item["de"] == base.MANIFIESTO), base.MANIFIESTO
            )
        merged_targets = {item["a"] for item in merged}
        report = preservation_report(
            {origin_by_clean[k]: v for k, v in sanitized.items()}, dest_by_origin, folder, merged_targets, regenerated
        )
        if report["perdidos"]:
            raise InvalidImport(f"se perderían archivos: {', '.join(report['perdidos'][:5])}")
        binaries = sorted(dst for dst, orig in written.items() if not _is_text(sanitized[orig]))
        if binaries:
            warnings.append(f"{len(binaries)} archivo(s) binario(s) se guardan en tu equipo; el borrador web solo admite texto")
        summary = {
            "id": system_id, "titulo": title, "aplicado": False, "ruta": None,
            "mapeados": mapped, "fusionados": merged, "conservados": preserved,
            "de_la_base": sorted(path for path in from_base if not path.startswith("scripts/uxyn/")),
            "renombrados": renamed, "ignorados": ignored, "binarios": binaries,
            "archivos": base.archivos_del_sistema(folder), "errores": spec.validate_system(folder), "avisos": warnings,
            "total_importados": len(sanitized), "modo": mode, "preservacion": report,
        }
        try:
            import implemented
            summary["implementado"] = implemented.evaluar(folder)
        except Exception as exc:  # noqa: BLE001 - evaluation must never block import
            warnings.append(f"no se pudo evaluar «implementado»: {exc}")
        if apply:
            if destination.exists():
                raise FileExistsError(f"ya existe {destination}")
            folder.rename(destination)
            summary.update(aplicado=True, ruta=str(destination))
        return summary
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def _delete_rel_path(folder: Path, rel_path: str) -> None:
    target = folder / rel_path
    if target.is_file():
        target.unlink()
        parent = target.parent
        while parent != folder and parent.is_dir() and not any(parent.iterdir()):
            parent.rmdir()
            parent = parent.parent


def _prune_redundant_starter(folder: Path, written: dict[str, str], from_base: set[str]) -> None:
    """Create mode: remove starter placeholders for pieces where the user already supplied content."""
    manifest = base.leer_manifiesto(folder)
    changed = False
    for piece in REDUNDANT_STARTER_PIECES:
        if not any(dst.startswith(piece + "/") for dst in written):
            continue
        for rel_path in sorted(path for path in from_base if path.startswith(piece + "/")):
            _delete_rel_path(folder, rel_path)
            from_base.discard(rel_path)
            changed = True
    if changed and (folder / "proceso").is_dir():
        present = sorted(p.stem for p in (folder / "proceso").glob("*.md") if p.name.lower() != "readme.md")
        ordered = [phase for phase in (manifest.get("proceso") or []) if phase in present]
        manifest["proceso"] = ordered + [phase for phase in present if phase not in ordered]
    if changed:
        catalog._write_manifest(folder, manifest)


# 1.x compatibility aliases
_sha = _sha256_bytes
preservacion = preservation_report
_borrar = _delete_rel_path
_retirar_arranque = _prune_redundant_starter


def importar(
    archivos: dict[str, bytes],
    pid: str = "",
    titulo: str = "",
    descripcion: str = "",
    familia: str = "",
    raiz: Path | None = None,
    aplicar: bool = True,
    nombre_origen: str = "",
    modo: str = "auto",
) -> dict:
    return import_system(
        archivos, system_id=pid, title=titulo, description=descripcion, family=familia,
        root=raiz, apply=aplicar, source_name=nombre_origen, mode=modo,
    )


from .importer import (  # noqa: E402, F401
    HIDDEN_PREFIX,
    IMPORT_MODES,
    InvalidImport,
    JUNK_PATTERN,
    MAX_FILES,
    REDUNDANT_STARTER_PIECES,
    _deep_merge,
    _extract_manifest,
    _strip_common_root,
    _title_from_id,
    _to_ascii_segment,
    detect_mode,
    merge_manifest,
    slug,
    target_path_for,
)
from .importer_single import (  # noqa: E402, F401
    _declare_extensions,
    _find_free_path,
    _is_text,
    _keep_core_only,
    _with_suffix,
)

