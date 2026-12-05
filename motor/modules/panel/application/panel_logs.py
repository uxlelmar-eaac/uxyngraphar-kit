"""In-memory ring buffer of panel API events for the UI Logs viewer."""
from __future__ import annotations

import threading
import time
from collections import deque

_MAX_EVENTS = 400
_IGNORED_PATHS = {"/api/latido", "/api/agente/progreso", "/api/registros"}
_queue: deque[dict] = deque(maxlen=_MAX_EVENTS)
_lock = threading.Lock()
_seq = 0


def record_event(*, method: str, path: str, status: int, ms: float, detail: str = "") -> None:
    base = (path or "").split("?", 1)[0]
    if base in _IGNORED_PATHS:
        return
    global _seq
    with _lock:
        _seq += 1
        _queue.appendleft({
            "id": _seq,
            "t": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "nivel": "error" if status >= 400 else "info",
            "origen": "panel",
            "titulo": f"{method} {base} \u2192 {status}",
            "detalle": (detail or "")[:500] or None,
            "ruta": base,
            "ms": round(ms),
            "ok": status < 400,
        })


def list_events(since: int = 0) -> list[dict]:
    with _lock:
        items = list(_queue)
    if since:
        items = [entry for entry in items if int(entry.get("id") or 0) > since]
    return items


# 1.x compatibility aliases
_MAX, _OMITIR, _cola = _MAX_EVENTS, _IGNORED_PATHS, _queue


def anotar(*, metodo: str, ruta: str, codigo: int, ms: float, detalle: str = "") -> None:
    record_event(method=metodo, path=ruta, status=codigo, ms=ms, detail=detalle)


def listar(desde: int = 0) -> list[dict]:
    return list_events(since=desde)
