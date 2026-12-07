"""Creator agent client (`uxyn`, creacion-agente protocol v2)."""
from __future__ import annotations

import os
import re
import threading
import time
import urllib.parse

import remoto as remote

TURN_TIMEOUT = 300
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PROGRESS_RE = re.compile(r"^[A-Za-z0-9-]{8,64}$")
MAX_ATTACHMENTS = 80
MAX_ATTACHMENT_CHARS = 100_000
MAX_ATTACHMENTS_CHARS = 200_000
CONTRACT = 2
ERROR_CODES = ("SIN_IA", "LIMITE", "PROVEEDOR", "SOLICITUD", "INTERNO")
_LOCAL_PROGRESS: dict[str, dict] = {}
_LOCK = threading.Lock()
_LOCAL_PROGRESS_TTL = 900
_STATE = {"sin_stream": bool(os.environ.get("UXYNGRAPHAR_UXYN_SIN_STREAM"))}


class AgentUnavailable(remote.SinServidor):
    """Server did not respond or rejected the agent request."""


class AgentError(AgentUnavailable):
    """Structured server error for uxyn contract v2 (`codigo` in ERROR_CODES)."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.codigo = code if code in ERROR_CODES else "INTERNO"


class _NoStream(Exception):
    """SSE live stream unavailable; fall back to polling progress."""

    def __init__(self, forever: bool = True, *, para_siempre: bool | None = None):
        super().__init__()
        self.para_siempre = forever if para_siempre is None else para_siempre


def _validate_slug(value: str) -> str:
    if not isinstance(value, str) or not SLUG_RE.match(value) or len(value) > 80:
        raise ValueError("borrador: identificador no v\u00e1lido")
    return value


def _handle_response(status: int, body: dict, label: str) -> dict:
    if status == 401:
        raise PermissionError(remote._mensaje(body, "sin sesi\u00f3n: inicia sesi\u00f3n en \u00abHerramienta y ajustes\u00bb"))
    if status >= 400:
        raise AgentUnavailable(remote._mensaje(body, f"{label}: el servidor respondi\u00f3 HTTP {status}"))
    return body


def info() -> dict:
    status, body = remote._pedir_json("/me/agente", metodo="GET", con_sesion=True)
    return _handle_response(status, body, "agente")


def _validate_attachments(items) -> list[dict]:
    """Validate text reference attachments [{nombre, contenido}] within size limits."""
    if not items:
        return []
    if not isinstance(items, list):
        raise ValueError("adjuntos: se esperaba una lista")
    if len(items) > MAX_ATTACHMENTS:
        raise ValueError(f"demasiados archivos adjuntos (m\u00e1ximo {MAX_ATTACHMENTS})")
    out, total = [], 0
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("adjuntos: cada archivo es {nombre, contenido}")
        name = str(item.get("nombre") or "").strip()[:200]
        content = item.get("contenido")
        if not name or not isinstance(content, str):
            raise ValueError("adjuntos: cada archivo necesita nombre y contenido de texto")
        if len(content) > MAX_ATTACHMENT_CHARS:
            raise ValueError(f"\u00ab{name}\u00bb es demasiado grande (m\u00e1ximo {MAX_ATTACHMENT_CHARS // 1000} mil caracteres)")
        total += len(content)
        out.append({"nombre": name, "contenido": content})
    if total > MAX_ATTACHMENTS_CHARS:
        raise ValueError(f"los adjuntos son demasiado grandes (m\u00e1ximo {MAX_ATTACHMENTS_CHARS // 1000} mil caracteres en total)")
    return out


def list_conversations(draft: str | None = None) -> list[dict]:
    """List uxyn conversations: [{id, titulo, borrador, actualizada}]."""
    path = "/me/agente/conversaciones"
    if draft:
        path += f"?borrador={urllib.parse.quote(_validate_slug(draft))}"
    status, body = remote._pedir_json(path, metodo="GET", con_sesion=True)
    _handle_response(status, body if isinstance(body, dict) else {}, "conversaciones")
    return body if isinstance(body, list) else []


def get_conversation(conversation_id: int) -> dict:
    status, body = remote._pedir_json(f"/me/agente/conversaciones/{int(conversation_id)}", metodo="GET", con_sesion=True)
    return _handle_response(status, body, "conversaci\u00f3n")


def delete_conversation(conversation_id: int) -> None:
    status, body = remote._pedir_json(
        f"/me/agente/conversaciones/{int(conversation_id)}", metodo="DELETE", con_sesion=True,
    )
    if status not in (200, 204):
        _handle_response(status, body if isinstance(body, dict) else {}, "borrar conversaci\u00f3n")


def _validate_progress(value) -> str:
    if not isinstance(value, str) or not PROGRESS_RE.match(value):
        raise ValueError("progreso: identificador no v\u00e1lido")
    return value


def _record_event(progress_id: str | None, event: dict) -> None:
    """Store in-memory phase/step events received during a live SSE turn."""
    if not progress_id or not isinstance(event, dict):
        return
    now = time.time()
    with _LOCK:
        for key in [k for k, v in _LOCAL_PROGRESS.items() if now - v["t"] > _LOCAL_PROGRESS_TTL]:
            del _LOCAL_PROGRESS[key]
        current = _LOCAL_PROGRESS.setdefault(progress_id, {"fase": None, "pasos": [], "t": now})
        current["t"] = now
        if event.get("tipo") == "fase":
            current["fase"] = event.get("fase")
        elif event.get("tipo") == "paso":
            step = {
                "herramienta": str(event.get("herramienta") or ""),
                "etiqueta": str(event.get("etiqueta") or ""),
                "estado": event.get("estado") if event.get("estado") in ("running", "ok", "failed") else "running",
            }
            idx = event.get("indice")
            steps = current["pasos"]
            if isinstance(idx, int) and 0 <= idx < len(steps):
                steps[idx] = step
            else:
                steps.append(step)


# 1.x compatibility aliases
remoto = remote
SEGUNDOS_TURNO, SLUG, PROGRESO = TURN_TIMEOUT, SLUG_RE, PROGRESS_RE
MAX_ADJUNTOS, MAX_CARACTERES_ADJUNTO, MAX_CARACTERES_ADJUNTOS = MAX_ATTACHMENTS, MAX_ATTACHMENT_CHARS, MAX_ATTACHMENTS_CHARS
AgenteNoDisponible, AgenteError, _SinStream = AgentUnavailable, AgentError, _NoStream
CONTRATO, CODIGOS_ERROR = CONTRACT, ERROR_CODES
_PROGRESO_LOCAL, _CANDADO, _SEGUNDOS_PROGRESO_LOCAL, _ESTADO = _LOCAL_PROGRESS, _LOCK, _LOCAL_PROGRESS_TTL, _STATE
_slug, _respuesta, _adjuntos = _validate_slug, _handle_response, _validate_attachments
conversaciones, conversacion, borrar_conversacion = list_conversations, get_conversation, delete_conversation
_progreso, _anotar_evento = _validate_progress, _record_event

from .agent_progress import (  # noqa: E402, F401
    _rutas_en, _turno_en_vivo, corregir, decidir, eventos_sse, progreso, propuestas, resultado_de_eventos, situacion, turno,
)
