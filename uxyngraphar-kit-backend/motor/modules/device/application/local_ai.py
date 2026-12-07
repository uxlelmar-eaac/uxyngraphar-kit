"""Local Creator AI facade (ADR 0013 and 0014): local models, CLI subscriptions, and account AI.

- Local endpoints: strictly http://127.0.0.1 / localhost (Ollama, LM Studio).
- CLI subscriptions: invokes official provider CLI without reading or copying user tokens.
- Remote server: delegates to POST /me/ia/completar with the device session.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

from . import local_ai_base as _base
from .local_ai_providers import LOCAL_ENDPOINTS

globals().update({k: v for k, v in vars(_base).items() if not k.startswith("__")})

PROBE_TIMEOUT = 1.5
RESPONSE_TIMEOUT = 180
MAX_CHARS = 200_000
DISALLOWED: dict[str, tuple[str, str]] = {}
PROVIDERS = ("servidor", *LOCAL_ENDPOINTS, *SUSCRIPCIONES)
BUNDLED_PATHS = {
    "claude": (
        "~/.config/Claude/claude-code/*/*/claude",
        "~/Library/Application Support/Claude/claude-code/*/*/claude",
        "~/AppData/Roaming/Claude/claude-code/*/*/claude.exe",
        "~/.claude/local/claude",
        "~/.config/Claude/claude-code-vm/*/claude",
    ),
}
CLI_TIMEOUT = 300
MAX_ARG_LEN = 100_000
_NO_AI_RE = re.compile(r"a[\u00f1n]ade una clave de ia|sin (ninguna )?clave de ia|no hay ninguna ia", re.IGNORECASE)
NO_AI_HELP = (
    "uxyn necesita una IA. Opciones (no se compra ni se guarda nada desde aqu\u00ed):\n"
    "  \u00b7 Clave de IA en tu cuenta: en la web de uxyngraphar, Cuenta \u2192 IA y conexiones (se guarda cifrada en el servidor).\n"
    "  \u00b7 Un modelo en este equipo, sin clave: Ollama (http://127.0.0.1:11434) o LM Studio (http://127.0.0.1:1234) "
    "con un modelo descargado.\n"
    "  \u00b7 Tu suscripci\u00f3n con su CLI oficial instalada y la sesi\u00f3n iniciada: Claude Code, Codex, GitHub Copilot CLI, "
    "Qwen Code, Cursor CLI, Kimi Code CLI, OpenCode o Gemini CLI.\n"
    "Qu\u00e9 hay disponible ahora en este equipo: \u00abuxyngraphar creador modelos\u00bb (y, en el panel, Conexiones)."
)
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


def _local_url(provider: str) -> str:
    url = LOCAL_ENDPOINTS[provider].rstrip("/")
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError(f"{provider}: solo se admiten direcciones locales (http://127.0.0.1:\u2026)")
    return url


def _request_json(url: str, body: dict | None, timeout: float) -> dict:
    payload = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(  # noqa: S310
        url, data=payload, method="POST" if payload else "GET",
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
            return json.loads(resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        exc.close()
        raise IaNoDisponible(f"{url}: HTTP {exc.code}") from None
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise IaNoDisponible(f"{url}: no responde ({getattr(exc, 'reason', exc)})") from None


def list_models() -> list[dict]:
    """Return responsive local models and installed CLI subscriptions."""
    out = []
    try:
        for item in _request_json(_local_url("ollama") + "/api/tags", None, PROBE_TIMEOUT).get("models", []):
            if isinstance(item, dict) and isinstance(item.get("name"), str):
                out.append({"proveedor": "ollama", "modelo": item["name"]})
    except (IaNoDisponible, ValueError):
        pass
    try:
        for item in _request_json(_local_url("lmstudio") + "/v1/models", None, PROBE_TIMEOUT).get("data", []):
            if isinstance(item, dict) and isinstance(item.get("id"), str):
                out.append({"proveedor": "lmstudio", "modelo": item["id"]})
    except (IaNoDisponible, ValueError):
        pass
    out += [
        {"proveedor": p, "modelo": "", "nombre": s["nombre"], "suscripcion": True, "riesgo": s["riesgo"]}
        for p, s in SUSCRIPCIONES.items() if ejecutable(s["cli"]) is not None
    ]
    return out


# 1.x compatibility aliases (defined before submodule imports to prevent circular ImportError)
SEGUNDOS_SONDEO, SEGUNDOS_RESPUESTA, MAX_CARACTERES = PROBE_TIMEOUT, RESPONSE_TIMEOUT, MAX_CHARS
LOCALES, NO_PERMITIDAS, PROVEEDORES, INCLUIDAS = LOCAL_ENDPOINTS, DISALLOWED, PROVIDERS, BUNDLED_PATHS
SEGUNDOS_CLI, MAX_ARGUMENTO, _SIN_IA, AYUDA_SIN_IA = CLI_TIMEOUT, MAX_ARG_LEN, _NO_AI_RE, NO_AI_HELP
INSTRUCCIONES_MEJORAR, INSTRUCCIONES_REVISAR, INSTRUCCIONES_FRAGMENTO = PROMPT_IMPROVE, PROMPT_REVIEW, PROMPT_FRAGMENT
_url_local, _pedir, modelos = _local_url, _request_json, list_models

from . import local_ai_session as _session  # noqa: E402
from . import local_ai_status as _status  # noqa: E402

globals().update({k: v for k, v in vars(_status).items() if not k.startswith("__")})
globals().update({k: v for k, v in vars(_session).items() if not k.startswith("__")})
