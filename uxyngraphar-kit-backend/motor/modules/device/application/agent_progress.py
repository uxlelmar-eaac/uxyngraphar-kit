"""Live SSE turns, progress polling, and proposal decisions for the Creator agent (`uxyn`)."""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request

import remoto as remote

from .agent import (
    SEGUNDOS_TURNO,
    AgenteError,
    AgenteNoDisponible,
    _CANDADO,
    _ESTADO,
    _PROGRESO_LOCAL,
    _SinStream,
    _adjuntos,
    _anotar_evento,
    _progreso,
    _respuesta,
    _slug,
)


def get_progress(progress_id: str) -> dict:
    """Return live progress from memory when streaming SSE, or poll server otherwise."""
    with _CANDADO:
        local = _PROGRESO_LOCAL.get(_progreso(progress_id))
        if local is not None:
            return {"fase": local["fase"], "pasos": [dict(p) for p in local["pasos"]], "en_vivo": True}
    status, res = remote._pedir_json(f"/me/agente/progreso/{_progreso(progress_id)}", metodo="GET", con_sesion=True, segundos=10)
    return _respuesta(status, res, "progreso")


def send_turn(
    message: str,
    conversation: int | None = None,
    draft: str | None = None,
    model: str = "",
    attachments: list | None = None,
    progress_id: str | None = None,
) -> dict:
    """Run one uxyn turn via SSE stream (with automatic fallback to classic POST)."""
    text = str(message or "").strip()
    if not text:
        raise ValueError("escribe un mensaje")
    body: dict = {"mensaje": text[:8000]}
    if conversation:
        body["conversacion"] = int(conversation)
    if draft:
        body["borrador"] = _slug(draft)
    if model:
        body["modelo"] = model
    files = _adjuntos(attachments)
    if files:
        body["adjuntos"] = files
    if progress_id:
        body["progreso"] = _progreso(progress_id)
    if not _ESTADO["sin_stream"]:
        try:
            return _live_turn(body, progress_id)
        except _SinStream as exc:
            _ESTADO["sin_stream"] = exc.para_siempre
    status, res = remote._pedir_json("/me/agente/turno", body, con_sesion=True, segundos=SEGUNDOS_TURNO)
    if status == 400 and body.get("progreso") and "progreso" in str(remote._mensaje(res, "")).lower():
        without = {k: v for k, v in body.items() if k != "progreso"}
        status, res = remote._pedir_json("/me/agente/turno", without, con_sesion=True, segundos=SEGUNDOS_TURNO)
    return _respuesta(status, res, "agente")


def parse_sse_events(lines):
    """Yield parsed JSON dict events from an SSE byte/text line stream."""
    chunks: list[str] = []
    for raw in lines:
        line = (raw.decode("utf-8") if isinstance(raw, bytes) else str(raw)).rstrip("\r\n")
        if not line:
            if chunks:
                try:
                    event = json.loads("\n".join(chunks))
                except ValueError:
                    event = None
                chunks = []
                if isinstance(event, dict):
                    yield event
            continue
        if line.startswith("data:"):
            chunks.append(line[5:].lstrip())
    if chunks:
        try:
            event = json.loads("\n".join(chunks))
        except ValueError:
            event = None
        if isinstance(event, dict):
            yield event


def result_from_events(events, progress_id: str | None = None) -> dict:
    """Consume live turn events, recording phases/steps and returning final result."""
    for event in events:
        kind = event.get("tipo")
        if kind in ("fase", "paso"):
            _anotar_evento(progress_id, event)
        elif kind == "resultado" and isinstance(event.get("resultado"), dict):
            return event["resultado"]
        elif kind == "error":
            raise AgenteError(str(event.get("codigo") or "INTERNO"), str(event.get("mensaje") or "uxyn no pudo terminar el turno"))
    raise AgenteNoDisponible(
        "la conexi\u00f3n con uxyn se cort\u00f3 antes de terminar; el turno puede haber seguido en el servidor: "
        "vuelve a abrir la conversaci\u00f3n para ver si dej\u00f3 cambios"
    )


def _live_turn(body: dict, progress_id: str | None) -> dict:
    """Execute POST /me/agente/turno/stream (SSE); raise _SinStream if unsupported."""
    url = remote.servidor()
    if not url:
        raise _SinStream(para_siempre=False)
    req = urllib.request.Request(  # noqa: S310
        url + "/me/agente/turno/stream",
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers={
            "User-Agent": f"uxyngraphar/{remote.esp.VERSION_MOTOR}",
            "Accept": "text/event-stream",
            "Content-Type": "application/json",
            **remote._autorizacion(),
        },
    )
    try:
        resp = urllib.request.urlopen(req, timeout=SEGUNDOS_TURNO)  # noqa: S310
    except urllib.error.HTTPError as exc:
        try:
            data = json.loads(exc.read().decode("utf-8") or "{}")
        except (ValueError, OSError):
            data = {}
        finally:
            exc.close()
        if exc.code in (404, 405):
            raise _SinStream() from None
        return _respuesta(exc.code, data if isinstance(data, dict) else {}, "agente")
    except TimeoutError:
        raise AgenteNoDisponible("uxyn tard\u00f3 demasiado en responder; vuelve a abrir la conversaci\u00f3n para ver si dej\u00f3 cambios") from None
    except (urllib.error.URLError, OSError):
        raise _SinStream(para_siempre=False) from None
    with resp:
        if "text/event-stream" not in str(resp.headers.get("Content-Type") or ""):
            raise _SinStream()
        try:
            return result_from_events(parse_sse_events(resp), progress_id)
        except OSError:
            raise AgenteNoDisponible("la conexi\u00f3n con uxyn se cort\u00f3; vuelve a abrir la conversaci\u00f3n para ver si dej\u00f3 cambios") from None


def list_proposals(draft: str, with_status: bool = False) -> list[dict]:
    """List pending/resolved proposals for a web draft, optionally annotating staleness."""
    slug = urllib.parse.quote(_slug(draft))
    status, res = remote._pedir_json(f"/me/creador/borradores/{slug}/propuestas", metodo="GET", con_sesion=True)
    if status == 404:
        return []
    _respuesta(status, res if isinstance(res, dict) else {}, "propuestas")
    items: list = res if isinstance(res, list) else []
    has_pending = any(
        f.get("estado") == "pendiente"
        for p in items if isinstance(p, dict)
        for f in (p.get("archivos") or []) if isinstance(f, dict)
    )
    if with_status and has_pending:
        try:
            import creador

            _, current = creador._web(draft)
        except Exception:  # noqa: BLE001
            current = None
        if current is not None:
            for prop in items:
                for entry in (prop.get("archivos") or []) if isinstance(prop, dict) else []:
                    if isinstance(entry, dict) and entry.get("estado") == "pendiente":
                        entry["situacion"] = proposal_status(entry, current)
    return items


def proposal_status(file_entry: dict, current_files: dict[str, str]) -> str:
    now = current_files.get(str(file_entry.get("ruta")))
    if now == file_entry.get("despues"):
        return "ya_aplicado"
    if now != file_entry.get("antes"):
        return "desfasado"
    return "aplicable"


def _paths_in(body) -> list[str]:
    """Recursively extract 'rutas' list from a 409 conflict payload."""
    if isinstance(body, dict):
        if isinstance(body.get("rutas"), list):
            return [str(x) for x in body["rutas"]]
        for val in body.values():
            found = _paths_in(val)
            if found:
                return found
    return []


def fix_proposal(draft: str, proposal_id: int, path: str, content: str) -> dict:
    """Patch proposed file content before accepting it."""
    slug = urllib.parse.quote(_slug(draft))
    status, res = remote._pedir_json(
        f"/me/creador/borradores/{slug}/propuestas/{int(proposal_id)}",
        {"ruta": str(path), "contenido": str(content)},
        metodo="PATCH",
        con_sesion=True,
    )
    return _respuesta(status, res, "corregir propuesta")


def decide_proposal(draft: str, proposal_id: int, accept: list[str], reject: list[str], force: bool = False) -> dict:
    """Accept or reject files in a proposal, returning {'desfasada': True, ...} on HTTP 409."""
    slug = urllib.parse.quote(_slug(draft))
    body: dict[str, object] = {"aceptar": [str(x) for x in accept], "rechazar": [str(x) for x in reject]}
    if force:
        body["forzar"] = True
    status, res = remote._pedir_json(f"/me/creador/borradores/{slug}/propuestas/{int(proposal_id)}", body, con_sesion=True)
    if status == 409:
        return {
            "desfasada": True,
            "rutas": _paths_in(res) or [str(x) for x in accept],
            "mensaje": remote._mensaje(res if isinstance(res, dict) else {}, "estos archivos cambiaron despu\u00e9s de la propuesta"),
        }
    return _respuesta(status, res, "propuesta")


# 1.x compatibility aliases
remoto = remote
progreso, eventos_sse, resultado_de_eventos, _turno_en_vivo = get_progress, parse_sse_events, result_from_events, _live_turn
situacion, _rutas_en, corregir = proposal_status, _paths_in, fix_proposal


def turno(mensaje: str, conversacion: int | None = None, borrador: str | None = None, modelo: str = "",
          adjuntos: list | None = None, progreso_id: str | None = None) -> dict:
    return send_turn(mensaje, conversacion, borrador, modelo, adjuntos, progreso_id)


def propuestas(borrador: str, con_situacion: bool = False) -> list[dict]:
    return list_proposals(borrador, with_status=con_situacion)


def decidir(borrador: str, propuesta: int, aceptar: list[str], rechazar: list[str], forzar: bool = False) -> dict:
    return decide_proposal(borrador, propuesta, aceptar, rechazar, force=forzar)
