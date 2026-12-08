"""Audit log: one JSON line per mutating operation in `registros/acciones.jsonl`.

Rotates past MAX_BYTES to `acciones.jsonl.1` and never fails the caller on I/O errors.
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path

import kit_home as home_mod

LOG_FILE = "registros/acciones.jsonl"
MAX_BYTES = 1024 * 1024
SOURCE = {"valor": "cli"}
_lock = threading.Lock()


def log_path() -> Path:
    return home_mod.carpeta() / LOG_FILE


def record(action: str, project: str = "", ids: list[str] | None = None, error: str = "", **extra) -> None:
    entry = {
        "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "origen": SOURCE["valor"],
        "accion": action,
        "proyecto": project,
        "ids": list(ids or []),
        "resultado": "error" if error else "ok",
        **({"error": error} if error else {}),
        **extra,
    }
    if not home_mod.carpeta().is_dir():
        return
    try:
        with _lock:
            target = log_path()
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.is_file() and target.stat().st_size > MAX_BYTES:
                os.replace(target, target.with_name(target.name + ".1"))
            with open(target, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass


def read_entries(limit: int = 100) -> list[dict]:
    """Return the latest `limit` audit entries, newest first."""
    out = []
    for path in (log_path(), log_path().with_name(log_path().name + ".1")):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for raw in reversed(lines):
            try:
                out.append(json.loads(raw))
            except ValueError:
                continue
            if len(out) >= limit:
                return out
    return out


# 1.x compatibility aliases
casa = home_mod
kit_home = home_mod
ARCHIVO, ORIGEN, _candado = LOG_FILE, SOURCE, _lock
ruta, registrar, leer = log_path, record, read_entries
