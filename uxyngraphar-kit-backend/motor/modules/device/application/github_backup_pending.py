"""Scheduled GitHub backup checks, lockfile handling, and background runner."""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import kit_home as home_mod

LOCK_FILE = "github.lock"


def pending_targets(now: float | None = None) -> list[str]:
    """Return backup targets currently due according to frequency and fingerprint (offline)."""
    now = time.time() if now is None else now
    data, state = _leer(), _estado()
    targets = ([GENERAL] if data[GENERAL] else []) + list(data["sistemas"])
    due = []
    for target in targets:
        cfg = data[GENERAL] if target == GENERAL else data["sistemas"][target]
        freq = cfg.get("frecuencia", "manual")
        if freq == "manual":
            continue
        entry = state.get(_clave(target)) or {}
        last_try, last_ok = _segundos(entry.get("intento")), _segundos(entry.get("ultimo_ok"))
        if entry.get("resultado") == "error" and last_try and now - last_try < ESPERA_TRAS_ERROR:
            continue
        try:
            changed = huella(target) != entry.get("huella")
        except (ValueError, FileNotFoundError, OSError):
            continue
        if not changed:
            continue
        if freq == "cambio":
            if not last_try or now - last_try >= ESPERA_CAMBIO:
                due.append(target)
        elif not last_ok or now - last_ok >= PERIODO[freq]:
            due.append(target)
    return due


def _acquire_lock() -> Path | None:
    path = home_mod.privada() / LOCK_FILE
    try:
        if path.exists() and time.time() - path.stat().st_mtime > 600:
            path.unlink(missing_ok=True)
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        return path
    except OSError:
        return None


def run_if_due(reason: str = "programado") -> list[dict]:
    """Run all due backups sequentially under a local lockfile. Never raises."""
    targets = pending_targets()
    if not targets:
        return []
    lock = _acquire_lock()
    if not lock:
        return []
    out = []
    try:
        for target in targets:
            try:
                res = respaldar(target, reason)
                out.append({"destino": target, "ok": True, "commit": res["commit"]})
            except (ErrorGitHub, ValueError, FileNotFoundError, OSError) as exc:
                out.append({"destino": target, "ok": False, "error": home_mod.mensaje_de_error(exc)})
    finally:
        lock.unlink(missing_ok=True)
    return out


def launch_in_background() -> bool:
    """Spawn `uxyngraphar respaldo si-toca` in a detached process when any backup is due."""
    if os.environ.get("UXYNGRAPHAR_SIN_RESPALDO_AUTO"):
        return False
    try:
        if not pending_targets():
            return False
    except (OSError, ValueError):
        return False
    cmd = [sys.executable, str(Path(__file__).resolve().parents[3] / "uxyngraphar.py"), "respaldo", "si-toca"]
    opts: dict = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "close_fds": True}
    if os.name == "nt":
        opts["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        opts["start_new_session"] = True
    try:
        subprocess.Popen(cmd, **opts)  # noqa: S603
    except OSError:
        return False
    return True


def watch(interval: int = 60) -> None:
    """Background thread used by the panel to periodically run due GitHub backups."""
    import threading

    def loop() -> None:
        while True:
            time.sleep(interval)
            try:
                run_if_due()
            except Exception:  # noqa: BLE001, S110
                pass

    threading.Thread(target=loop, daemon=True, name="uxy-respaldo-github").start()


from .github_backup import (  # noqa: E402
    ESPERA_CAMBIO,
    ESPERA_TRAS_ERROR,
    GENERAL,
    PERIODO,
    ErrorGitHub,
    _clave,
    _estado,
    _leer,
)
from .github_backup_sync import _segundos, huella, respaldar  # noqa: E402

# 1.x compatibility aliases
casa, CERROJO = home_mod, LOCK_FILE
pendientes, _cerrojo, si_toca, lanzar_en_fondo, vigilar = pending_targets, _acquire_lock, run_if_due, launch_in_background, watch
