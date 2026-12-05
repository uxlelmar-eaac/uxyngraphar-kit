"""Resolve installable governance system sources: local catalog and remote server.

When a system exists in both local catalog and remote server, the higher version wins
(ties favor the local catalog). When an explicit `cat` path is passed, only that folder is used.
"""
from __future__ import annotations

import shutil
from pathlib import Path

import catalogo as catalog
import especificacion as spec
import remoto as remote

base = spec.base


def local_catalog_dir(cat: Path | None = None) -> Path | None:
    """Return local catalog directory (where `crear` writes), or None if absent."""
    if cat:
        return Path(cat)
    folder = catalog.catalogo()
    return folder if folder.is_dir() else None


def local_versions(cat: Path | None = None) -> dict[str, str]:
    folder = local_catalog_dir(cat)
    return catalog.versiones(folder) if folder else {}


def remote_versions() -> dict[str, dict]:
    try:
        return remote.versiones_disponibles()
    except (remote.SinServidor, ValueError, PermissionError):
        return {}


def sync_library(notify=None) -> dict:
    """Sync acquired and owned systems into local cache (`remoto.sincronizar`)."""
    res = remote.sincronizar(notify)
    return {**res, "lista_descargados": res["descargados"], "descargados": len(res["descargados"])}


def known_ids() -> list[str]:
    """Return IDs from local catalog and cached remote index without network access."""
    saved = [*remote._indice_guardado().get("sistemas", []), *remote._sistemas_biblioteca()]  # noqa: SLF001
    return sorted(set(local_versions()) | {s.get("id") for s in saved if isinstance(s, dict) and s.get("id")})


def _pick_source(system_id: str, local_ver: str | None, remote_info: dict | None) -> str | None:
    if local_ver and (not remote_info or spec.version_tupla(local_ver) >= spec.version_tupla(remote_info["version"])):
        return "local"
    return "servidor" if remote_info else None


def available_versions(cat: Path | None = None) -> dict[str, str]:
    """Return the winning installable version for each known system."""
    loc = local_versions(cat)
    if cat:
        return loc
    rem = remote_versions()
    out = {}
    for sid in sorted(set(loc) | set(rem)):
        out[sid] = loc[sid] if _pick_source(sid, loc.get(sid), rem.get(sid)) == "local" else rem[sid]["version"]
    return out


def source_origins(cat: Path | None = None) -> dict[str, str | None]:
    """Return per-id winning origin ('local' or 'servidor')."""
    loc = local_versions(cat)
    rem = {} if cat else remote_versions()
    return {sid: _pick_source(sid, loc.get(sid), rem.get(sid)) for sid in sorted(set(loc) | set(rem))}


def build_from_source(system_id: str, destination: Path, cat: Path | None = None) -> Path:
    """Build or fetch `system_id` into `destination/<id>/` from local catalog or remote cache."""
    folder = local_catalog_dir(cat)
    loc = catalog.versiones(folder).get(system_id) if folder else None
    rem = None if cat else remote_versions().get(system_id)
    if _pick_source(system_id, loc, rem) == "local":
        return catalog.construir(system_id, destination, folder)
    if not rem:
        where = "el cat\u00e1logo" if cat else "el cat\u00e1logo local ni el servidor"
        raise FileNotFoundError(f"\u00ab{system_id}\u00bb no est\u00e1 en {where} (b\u00fascalo con: uxyngraphar buscar)")
    fetched = remote.traer(f"{rem['editor']}/{system_id}@{rem['version']}")
    target = Path(destination) / system_id
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(fetched, target, copy_function=shutil.copy)
    for item in target.rglob("*"):
        if item.is_file():
            item.chmod(0o644 | (0o100 if item.suffix == ".py" else 0))
    return target


# 1.x compatibility aliases
catalogo, esp, remoto = catalog, spec, remote
carpeta_local, locales, remotas = local_catalog_dir, local_versions, remote_versions
sincronizar_biblioteca, ids_conocidos, _elegir = sync_library, known_ids, _pick_source
versiones, origenes, construir = available_versions, source_origins, build_from_source
