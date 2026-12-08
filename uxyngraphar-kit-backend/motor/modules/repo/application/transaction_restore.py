"""Project transaction restore, backup pruning, undo, and per-project lock management."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

import kit_home
import specification as spec
casa = kit_home

base = spec.base
MAX_BACKUPS = 3
MANIFEST_FILE = "transaccion.json"
LOCK_FILE = ".bloqueo"
_thread_state = threading.local()  # per-thread: panel handles each request in its own thread


def backup_root(app_root: Path) -> Path:
    app_root = Path(app_root).resolve()
    key = hashlib.sha256(str(app_root).encode("utf-8")).hexdigest()[:12]
    return kit_home.carpeta() / "respaldos" / "proyectos" / f"{app_root.name}-{key}"


# Controlled circular import: transaction.py imports this module at the bottom after defining these symbols.
from .transaction import (  # noqa: E402
    ProjectBusyError,
    _copy_entry,
    create_backup,
    fingerprint,
    remove_path,
    save_good_flow,
    tracked_paths,
)


def restore_backup(app_root: Path, backup_dir: Path) -> None:
    """Restore the project to the exact snapshot stored in `backup_dir`."""
    app_root = Path(app_root).resolve()
    data = json.loads((Path(backup_dir) / MANIFEST_FILE).read_text(encoding="utf-8"))
    for rel_path in tracked_paths():
        current = app_root / rel_path
        if current.is_symlink():
            continue
        if rel_path == base.CARPETA_SISTEMAS_DE_GOBERNANZA and "sistemas_parcial" in data:
            for system_id in data["sistemas_parcial"]:
                remove_path(current / system_id)
                remove_path(current / f".{system_id}.anterior")
                if system_id in data["sistemas_presentes"]:
                    _copy_entry(Path(backup_dir) / "copia" / rel_path / system_id, current / system_id)
            for leftover in current.glob(".construyendo-*") if current.is_dir() else []:
                remove_path(leftover)
            if current.is_dir() and not any(current.iterdir()):
                current.rmdir()
            continue
        remove_path(current)
        if rel_path in data["presentes"]:
            _copy_entry(Path(backup_dir) / "copia" / rel_path, current)
    # Remove empty work directories created during a failed transaction.
    work_dir = app_root / base.CARPETA_TRABAJO
    if "trabajo" in data and work_dir.is_dir():
        for entry_dir in work_dir.iterdir():
            if entry_dir.is_dir() and entry_dir.name not in data["trabajo"] and not any(entry_dir.iterdir()):
                entry_dir.rmdir()
        if not data.get("trabajo_existia", True) and not any(work_dir.iterdir()):
            work_dir.rmdir()
    root_dir = app_root / base.CARPETA_RAIZ
    if root_dir.is_dir() and not any(root_dir.iterdir()):
        root_dir.rmdir()
    import generate
    generate.record_flow_fingerprint(app_root)
    _mark_closed(backup_dir)


def _mark_closed(backup_dir: Path) -> None:
    manifest_path = Path(backup_dir) / MANIFEST_FILE
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    data["en_curso"] = False
    manifest_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _sort_key(folder: Path) -> tuple[str, int]:
    """Chronological backup key: timestamp first, then numeric `~N` tie-breaker."""
    stamp, _, suffix = folder.name.partition("~")
    return stamp, int(suffix) if suffix.isdigit() else 1


def backup_dirs(app_root: Path) -> list[Path]:
    """Return project backup directories ordered oldest to newest."""
    return sorted((d for d in backup_root(app_root).glob("*") if (d / MANIFEST_FILE).is_file()), key=_sort_key)


def kept_backups() -> int:
    """Return how many backups to retain per project from `casa.json` (minimum 1)."""
    from . import transaction as tx_mod
    default_limit = tx_mod.GUARDADOS if tx_mod.GUARDADOS != tx_mod.MAX_BACKUPS else MAX_BACKUPS
    value = kit_home.leer_json(kit_home.ARCHIVO_FORMATO, {}).get("respaldos_por_proyecto", default_limit)
    return value if isinstance(value, int) and value >= 1 else default_limit


def _prune_backups(app_root: Path) -> None:
    existing = backup_dirs(app_root)
    for folder in existing[:max(0, len(existing) - kept_backups())]:
        remove_path(folder)


def list_backups(app_root: Path) -> list[dict]:
    """Return completed project backups newest-first: `{nombre, fecha, motivo}`."""
    result = []
    for folder in reversed(backup_dirs(app_root)):
        try:
            data = json.loads((folder / MANIFEST_FILE).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not data.get("en_curso"):
            result.append({"nombre": folder.name, "fecha": data.get("fecha", ""), "motivo": data.get("motivo", "")})
    return result


def undo_change(app_root: Path, name: str | None = None) -> dict:
    """Restore the project to its state before `name` (latest by default) inside a new transaction."""
    app_root = Path(app_root).resolve()
    available = {row["nombre"]: row for row in list_backups(app_root)}
    if not available:
        raise ValueError("no hay cambios que deshacer en este proyecto")
    selected = name or next(iter(available))
    if selected not in available:
        raise ValueError(f"no existe el respaldo «{selected}»; disponibles: {', '.join(available)}")
    source = backup_root(app_root) / selected
    with project_transaction(app_root, f"deshacer {available[selected]['motivo']} ({selected})"):
        temp_dir = Path(tempfile.mkdtemp(prefix="uxy-undo-"))
        copy_dir = temp_dir / selected
        shutil.copytree(source, copy_dir)  # restore_backup mutates manifest; operate on a copy
        try:
            restore_backup(app_root, copy_dir)
        finally:
            remove_path(temp_dir)
    return {"deshecho": selected, **available[selected]}


def interrupted_backup(app_root: Path) -> Path | None:
    """Return the latest in-progress (`en_curso`) backup if a previous transaction crashed."""
    for folder in reversed(backup_dirs(app_root)):
        try:
            if json.loads((folder / MANIFEST_FILE).read_text(encoding="utf-8")).get("en_curso"):
                return folder
        except (OSError, ValueError):
            continue
    return None


def latest_backup(app_root: Path) -> Path | None:
    existing = backup_dirs(app_root)
    return existing[-1] if existing else None


def _thread_map(name: str) -> dict[str, int]:
    if not hasattr(_thread_state, name):
        setattr(_thread_state, name, {})
    return getattr(_thread_state, name)


def _is_stale_lock(path: Path) -> bool:
    """Return True if the lock owner process is dead or the lock file is unreadable and >60s old."""
    import processes
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return not processes.vivo(data.get("pid"))
    except FileNotFoundError:
        return True
    except (OSError, ValueError, AttributeError):
        try:
            return time.time() - path.stat().st_mtime > 60
        except OSError:
            return True


def lock_holder(app_root: Path) -> dict | None:
    """Return active lock metadata `{pid, fecha, motivo}` if held by a live process, else None."""
    lock_path = backup_root(app_root) / LOCK_FILE
    if not lock_path.is_file() or _is_stale_lock(lock_path):
        return None
    try:
        return json.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


@contextmanager
def project_lock(app_root: Path, reason: str = ""):
    """Cross-process and cross-thread lock for mutating a project (re-entrant within the same thread)."""
    key = str(Path(app_root).resolve())
    held = _thread_map("candados")
    if held.get(key):
        held[key] += 1
        try:
            yield
        finally:
            held[key] -= 1
        return
    lock_path = backup_root(app_root) / LOCK_FILE
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(3):
        try:
            fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            if _is_stale_lock(lock_path):
                lock_path.unlink(missing_ok=True)
                continue
            info = lock_holder(app_root) or {}
            raise ProjectBusyError(
                f"hay otro cambio en curso en este proyecto ({info.get('motivo') or 'otro proceso'}, "
                f"pid {info.get('pid', '?')}, desde {info.get('fecha', '?')}); espera a que termine "
                "y vuelve a intentarlo"
            ) from None
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(
                {"pid": os.getpid(), "hilo": threading.get_ident(), "motivo": reason, "fecha": time.strftime("%Y-%m-%dT%H:%M:%S")},
                stream,
            )
        break
    else:
        raise ProjectBusyError("no pude tomar el candado del proyecto; vuelve a intentarlo")
    held[key] = 1
    try:
        yield
    finally:
        held.pop(key, None)
        lock_path.unlink(missing_ok=True)


@contextmanager
def project_transaction(app_root: Path, reason: str, systems: list[str] | None = None):
    """Backup, run block, and restore on any exception while holding the project lock."""
    key = str(Path(app_root).resolve())
    active = _thread_map("transacciones")
    if key in active:  # nested transaction: outer one owns the backup
        yield None
        return
    with project_lock(app_root, reason):
        active[key] = 1
        try:
            before = fingerprint(app_root, systems)
            backup_dir = create_backup(app_root, reason, systems)
            try:
                yield backup_dir
            except BaseException:
                restore_backup(app_root, backup_dir)
                remove_path(backup_dir)
                raise
            if fingerprint(app_root, systems) == before:
                remove_path(backup_dir)
            else:
                _mark_closed(backup_dir)
                _prune_backups(app_root)
            save_good_flow(app_root)
        finally:
            active.pop(key, None)


# 1.x compatibility aliases
_hilo, carpeta_respaldos = _thread_state, backup_root
restaurar, _cerrar, _orden, respaldos, guardados, _podar = restore_backup, _mark_closed, _sort_key, backup_dirs, kept_backups, _prune_backups
listar, deshacer, interrumpida, ultimo = list_backups, undo_change, interrupted_backup, latest_backup
_de_este_hilo, _abandonado, ocupado, candado = _thread_map, _is_stale_lock, lock_holder, project_lock


@contextmanager
def transaccion(raiz_app: Path, motivo: str, sistemas: list[str] | None = None):
    with project_transaction(raiz_app, motivo, systems=sistemas) as backup_dir:
        yield backup_dir
