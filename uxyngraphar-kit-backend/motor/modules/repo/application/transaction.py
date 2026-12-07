"""Project changes as atomic transactions: backs up engine-managed paths outside the repo under
`respaldos/proyectos/` before mutating, and restores on failure. A per-project `.bloqueo` lock
(created with O_EXCL) prevents concurrent processes from clobbering each other's changes."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import sys
import tempfile  # noqa: F401
import threading  # noqa: F401
import time
from contextlib import contextmanager  # noqa: F401
from pathlib import Path

import kit_home  # noqa: F401
import specification as spec

base = spec.base
MAX_BACKUPS = 3
MANIFEST_FILE = "transaccion.json"
LOCK_FILE = ".bloqueo"
GOOD_FLOW_FILE = "FLUJO-bueno.json"


class ProjectBusyError(RuntimeError):
    """Another process is currently modifying this project."""


def tracked_paths() -> list[str]:
    """Return repo-relative paths that the engine may modify in a target project."""
    import protections
    return [
        base.CARPETA_SISTEMAS_DE_GOBERNANZA,
        f"{base.CARPETA_RAIZ}/{spec.INDEX_FILE}",
        f"{base.CARPETA_RAIZ}/{spec.FLOW_FILE}",
        "AGENTES.md", "AGENTS.md", "CLAUDE.md", ".github/copilot-instructions.md",
        protections.CLAUDE_SETTINGS, *protections.EXCLUSION_FILES,
    ]


def _force_writable(func, path, _exc):
    os.chmod(path, stat.S_IWRITE | stat.S_IREAD | stat.S_IEXEC)
    func(path)


def remove_path(path: Path) -> None:
    path = Path(path)
    if path.is_symlink() or path.is_file():
        try:
            path.unlink()
        except PermissionError:
            os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
            path.unlink()
    elif path.is_dir():
        if sys.version_info >= (3, 12):
            shutil.rmtree(path, onexc=_force_writable)
        else:
            shutil.rmtree(path, onerror=_force_writable)


def _hardlink_or_copy(src: str, dst: str) -> None:
    """Use hard links when supported for read-only installed systems, falling back to `copy2`."""
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def _copy_entry(src: Path, dst: Path, hardlink: bool = False) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir():
        shutil.copytree(
            src, dst,
            ignore=shutil.ignore_patterns(".construyendo-*", ".*.anterior", "__pycache__"),
            copy_function=_hardlink_or_copy if hardlink else shutil.copy2,
        )
    else:
        shutil.copy2(src, dst)


def save_good_flow(app_root: Path) -> None:
    """Persist the last valid `flujo.uxyn.json` alongside backups so `repair` can recover it."""
    app_root = Path(app_root).resolve()
    flow_file = app_root / base.CARPETA_RAIZ / spec.FLOW_FILE
    import generate
    try:
        text = flow_file.read_text(encoding="utf-8") if flow_file.is_file() and not flow_file.is_symlink() else ""
        is_valid = bool(text) and not spec.validate_flow(json.loads(text), {m["id"] for m in generate.installed_systems(app_root)})
    except (OSError, ValueError):
        return
    if is_valid:
        target = backup_root(app_root) / GOOD_FLOW_FILE
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")


def fingerprint(app_root: Path, systems: list[str] | None = None) -> str:
    """Compute a SHA-256 digest of all engine-managed paths to detect no-op transactions."""
    app_root = Path(app_root).resolve()
    digest = hashlib.sha256()
    for rel_path in tracked_paths():
        source = app_root / rel_path
        roots = [source / sid for sid in systems] if rel_path == base.CARPETA_SISTEMAS_DE_GOBERNANZA and systems is not None else [source]
        for root_item in roots:
            if root_item.is_symlink() or not root_item.exists():
                digest.update(f"{'L' if root_item.is_symlink() else '-'} {root_item.relative_to(app_root).as_posix()}\0".encode())
                continue
            for path in [root_item, *sorted(root_item.rglob("*"))] if root_item.is_dir() else [root_item]:
                digest.update(path.relative_to(app_root).as_posix().encode("utf-8") + b"\0")
                if path.is_file() and not path.is_symlink():
                    digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def create_backup(app_root: Path, reason: str, systems: list[str] | None = None) -> Path:
    """Snapshot engine-managed paths outside the repo (limited to `systems` when partial)."""
    app_root = Path(app_root).resolve()
    folder = backup_root(app_root) / time.strftime("%Y%m%d-%H%M%S")
    counter = 1
    while folder.exists():
        counter += 1
        folder = folder.with_name(f"{folder.name.split('~')[0]}~{counter:03d}")
    present, partial_present = [], []
    for rel_path in tracked_paths():
        source = app_root / rel_path
        if source.is_symlink():
            continue
        if rel_path == base.CARPETA_SISTEMAS_DE_GOBERNANZA and systems is not None:
            for system_id in systems:
                if (source / system_id).is_dir():
                    _copy_entry(source / system_id, folder / "copia" / rel_path / system_id, hardlink=True)
                    partial_present.append(system_id)
            continue
        if source.exists():
            _copy_entry(source, folder / "copia" / rel_path, hardlink=rel_path == base.CARPETA_SISTEMAS_DE_GOBERNANZA)
            present.append(rel_path)
    folder.mkdir(parents=True, exist_ok=True)
    work_dir = app_root / base.CARPETA_TRABAJO
    prev_work = sorted(d.name for d in work_dir.iterdir() if d.is_dir()) if work_dir.is_dir() else []
    payload = {
        "raiz": str(app_root), "motivo": reason, "presentes": present, "trabajo": prev_work,
        "trabajo_existia": work_dir.is_dir(), "en_curso": True,
        **({"sistemas_parcial": list(systems), "sistemas_presentes": partial_present} if systems is not None else {}),
        "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    (folder / MANIFEST_FILE).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return folder


# 1.x compatibility aliases
casa, esp = kit_home, spec
GUARDADOS, MANIFIESTO, CANDADO, FLUJO_BUENO = MAX_BACKUPS, MANIFEST_FILE, LOCK_FILE, GOOD_FLOW_FILE
ProyectoOcupado = ProjectBusyError
elementos, borrar, _copiar, guardar_flujo_bueno = tracked_paths, remove_path, _copy_entry, save_good_flow


def huella(raiz_app: Path, sistemas: list[str] | None = None) -> str:
    return fingerprint(raiz_app, systems=sistemas)


def respaldar(raiz_app: Path, motivo: str, sistemas: list[str] | None = None) -> Path:
    return create_backup(raiz_app, motivo, systems=sistemas)


from .transaccion_restaurar import (  # noqa: E402, F401
    _abandonado, _cerrar, _de_este_hilo, _hilo, _orden, _podar, backup_root, candado,
    carpeta_respaldos, deshacer, guardados, interrumpida, listar, ocupado, respaldos,
    restaurar, transaccion, ultimo,
)
