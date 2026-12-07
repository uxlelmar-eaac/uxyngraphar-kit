"""Local Creator AI completion, file improvement, review, and CLI login status."""
from __future__ import annotations

from .local_ai_base import IaNoDisponible, _BLOQUEO_LOGIN, _SESIONES_LOGIN, _snapshot_login  # noqa: E402
from .local_ai_providers import (  # noqa: E402
    AYUDA_SIN_IA, INCLUIDAS, LOCALES, MAX_ARGUMENTO, NO_PERMITIDAS, PROVEEDORES,
    SEGUNDOS_CLI, SUSCRIPCIONES, SUSCRIPCIONES_WEB, _SIN_IA, _cli, _pedir, _plano, _url_local,
)
from .local_ai_session import _terminar_proceso  # noqa: E402

PROMPT_IMPROVE = (
    "Eres el asistente del Creador de uxyngraphar. Mejoras un archivo de un sistema de gobernanza (protocolo del kit). "
    "Devuelve SOLO el contenido completo del archivo mejorado, sin explicaciones ni bloques ```. Conserva el formato "
    "(Markdown o JSON v\u00e1lido), los identificadores, los marcadores de fichas y el frontmatter."
)
PROMPT_REVIEW = (
    "Eres revisor de sistemas de gobernanza de uxyngraphar. Lee los archivos y devuelve un informe breve en Markdown: "
    "\u00abProblemas\u00bb (lo que impide usarlo bien) y \u00abSugerencias\u00bb (mejoras), cada punto con el archivo afectado."
)
PROMPT_FRAGMENT = (
    "Eres el asistente del Creador de uxyngraphar. Mejoras UN fragmento de un archivo de un sistema de gobernanza para "
    "agentes de IA: m\u00e1s claro, concreto y comprobable. Devuelve SOLO el texto que sustituye al fragmento, sin "
    "explicaciones, comillas ni bloques ```. Conserva el idioma, el formato Markdown o JSON del fragmento y su extensi\u00f3n "
    "aproximada; no repitas el resto del archivo."
)
PROBE_TIMEOUT = 1.5
RESPONSE_TIMEOUT = 180
MAX_CHARS = 200_000


def cli_login_status(session_id: str) -> dict:
    """Return current status snapshot of a CLI login launched from the panel."""
    with _BLOQUEO_LOGIN:
        session = _SESIONES_LOGIN.get(session_id)
        if not session:
            raise ValueError("sesi\u00f3n de inicio no encontrada")
        return _snapshot_login(session)


def cancel_cli_login(session_id: str) -> dict:
    """Cancel an in-progress CLI login and terminate its subprocess."""
    with _BLOQUEO_LOGIN:
        session = _SESIONES_LOGIN.get(session_id)
        if not session:
            raise ValueError("sesi\u00f3n de inicio no encontrada")
        if session["estado"] == "en_curso":
            session["estado"] = "cancelado"
            proc = session["proc"]
        else:
            proc = None
        snap = _snapshot_login(session)
    _terminar_proceso(proc)
    return snap


def _build_messages(system_prompt: str, messages: list[dict]) -> list[dict]:
    cleaned = [
        {"role": m["role"], "content": str(m["content"])}
        for m in messages
        if isinstance(m, dict) and m.get("role") in ("user", "assistant") and m.get("content")
    ]
    if not cleaned:
        raise ValueError("falta el mensaje")
    if sum(len(m["content"]) for m in cleaned) + len(system_prompt) > MAX_CHARS:
        raise ValueError("la conversaci\u00f3n es demasiado larga")
    return ([{"role": "system", "content": system_prompt}] if system_prompt else []) + cleaned


def complete(provider: str, messages: list[dict], system_prompt: str = "", model: str = "") -> dict:
    """Run a completion via local server or official CLI. Return {texto, modelo, proveedor}."""
    from . import local_ai as public

    if public.completar is not completar:
        return public.completar(provider, messages, system_prompt, model)
    if provider == "servidor":
        raise IaNoDisponible(
            "La v\u00eda \u00abservidor\u00bb (claves de la cuenta) ya no est\u00e1 en el kit (1.7.0). "
            "Usa Ollama, LM Studio o una CLI oficial, o completa con IA en la web."
        )
    if provider not in PROVEEDORES:
        raise ValueError(f"proveedor: uno de {', '.join(PROVEEDORES)}")
    all_msgs = _build_messages(system_prompt, messages)
    if provider in SUSCRIPCIONES:
        return {"texto": _cli(provider, _plano(all_msgs)), "modelo": SUSCRIPCIONES[provider]["nombre"], "proveedor": provider}
    if not model:
        raise ValueError("elige un modelo local")
    if provider == "ollama":
        res = _pedir(_url_local("ollama") + "/api/chat", {"model": model, "messages": all_msgs, "stream": False}, RESPONSE_TIMEOUT)
        text = (res.get("message") or {}).get("content", "")
    else:
        res = _pedir(_url_local("lmstudio") + "/v1/chat/completions", {"model": model, "messages": all_msgs, "stream": False}, RESPONSE_TIMEOUT)
        text = ((res.get("choices") or [{}])[0].get("message") or {}).get("content", "")
    if not isinstance(text, str) or not text.strip():
        raise IaNoDisponible(f"{provider}: respuesta vac\u00eda")
    return {"texto": text, "modelo": model, "proveedor": provider}


def strip_fences(text: str) -> str:
    """Strip outer triple-backtick fences if the model wrapped its output."""
    stripped = text.strip()
    if stripped.startswith("```") and stripped.endswith("```"):
        stripped = stripped.split("\n", 1)[1] if "\n" in stripped else ""
        stripped = stripped.rsplit("```", 1)[0]
    return stripped.rstrip() + "\n"


def improve(provider: str, model: str, rel_path: str, content: str, instruction: str) -> dict:
    goal = instruction or "claridad, precisi\u00f3n y completitud"
    prompt = f"Archivo: {rel_path}\nQu\u00e9 mejorar: {goal}\n\n---\n{content}"
    res = complete(provider, [{"role": "user", "content": prompt}], PROMPT_IMPROVE, model)
    return {**res, "propuesta": strip_fences(res["texto"])}


def improve_fragment(provider: str, model: str, rel_path: str, content: str, fragment: str, instruction: str) -> dict:
    """Rewrite only `fragment` using the full file as context."""
    if not fragment.strip():
        raise ValueError("fragmento: selecciona el texto que quieres mejorar")
    goal = instruction or "claridad, precisi\u00f3n y lo que falte"
    prompt = (
        f"Archivo: {rel_path}\nQu\u00e9 mejorar: {goal}\n\n"
        f"=== Archivo completo (contexto) ===\n{content[:MAX_CHARS // 2]}\n\n"
        f"=== Fragmento que debes reescribir ===\n{fragment}"
    )
    res = complete(provider, [{"role": "user", "content": prompt}], PROMPT_FRAGMENT, model)
    proposal = strip_fences(res["texto"])
    if not fragment.endswith("\n"):
        proposal = proposal.rstrip("\n")
    return {**res, "propuesta": proposal}


def review(provider: str, model: str, files: dict[str, str]) -> dict:
    body = "\n\n".join(f"=== {rel} ===\n{txt}" for rel, txt in sorted(files.items()))[:MAX_CHARS - 4000]
    return complete(provider, [{"role": "user", "content": body}], PROMPT_REVIEW, model)


# 1.x compatibility aliases
INSTRUCCIONES_MEJORAR, INSTRUCCIONES_REVISAR, INSTRUCCIONES_FRAGMENTO = PROMPT_IMPROVE, PROMPT_REVIEW, PROMPT_FRAGMENT
SEGUNDOS_SONDEO, SEGUNDOS_RESPUESTA, MAX_CARACTERES = PROBE_TIMEOUT, RESPONSE_TIMEOUT, MAX_CHARS
estado_sesion_cli, cancelar_sesion_cli, _mensajes = cli_login_status, cancel_cli_login, _build_messages
completar, sin_cercas, mejorar, mejorar_fragmento, revisar = complete, strip_fences, improve, improve_fragment, review
