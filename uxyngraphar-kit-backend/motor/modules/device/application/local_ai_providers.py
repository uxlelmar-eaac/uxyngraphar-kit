"""Local AI provider tables and localhost/CLI execution helpers."""
from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request

from .local_ai_base import AiUnavailable, SUBSCRIPTIONS, WEB_SUBSCRIPTIONS, find_executable

LOCAL_ENDPOINTS = {
    "ollama": os.environ.get("UXYNGRAPHAR_OLLAMA_URL", "http://127.0.0.1:11434"),
    "lmstudio": os.environ.get("UXYNGRAPHAR_LMSTUDIO_URL", "http://127.0.0.1:1234"),
}
DISALLOWED: dict[str, tuple[str, str]] = {}
PROVIDERS = (*LOCAL_ENDPOINTS, *SUBSCRIPTIONS)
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


def _flatten_messages(messages: list[dict]) -> str:
    """Flatten chat history into a single prompt for non-interactive CLI invocations."""
    parts = []
    labels = {"system": "Instrucciones", "user": "Persona", "assistant": "T\u00fa (antes)"}
    for msg in messages:
        parts.append(f"## {labels[msg['role']]}\n{msg['content']}")
    parts.append("Responde ahora solo con tu siguiente mensaje para la persona, en texto, sin usar herramientas.")
    return "\n\n".join(parts)


def _run_cli(provider: str, text: str) -> str:
    """Execute official provider CLI in an empty temp directory and return its reply."""
    info = SUBSCRIPTIONS[provider]
    exe = find_executable(info["cli"])
    if exe is None:
        raise AiUnavailable(
            f"{info['nombre']}: no est\u00e1 instalada en este equipo "
            f"(\u00ab{info['cli']}\u00bb no aparece en el PATH ni dentro de su app de escritorio)"
        )
    uses_arg = "{texto}" in info["orden"]
    if uses_arg and len(text) > MAX_ARG_LEN:
        raise ValueError(f"{info['nombre']}: la conversaci\u00f3n es demasiado larga para pasarla a la CLI")
    with tempfile.TemporaryDirectory(prefix="uxyngraphar-ia-") as work_dir:
        out_path = os.path.join(work_dir, "respuesta.txt")
        cmd = [
            exe if arg == info["cli"] else out_path if arg == "{salida}" else text if arg == "{texto}" else arg
            for arg in info["orden"]
        ]
        if os.name == "nt" and exe.lower().endswith((".cmd", ".bat")):
            cmd = ["cmd.exe", "/c", *cmd]
        try:
            proc = subprocess.run(  # noqa: S603
                cmd, input=None if uses_arg else text, capture_output=True, text=True,
                cwd=work_dir, timeout=CLI_TIMEOUT, check=False,
            )
        except subprocess.TimeoutExpired:
            raise AiUnavailable(f"{info['nombre']}: no respondi\u00f3 en {CLI_TIMEOUT} s") from None
        except OSError as exc:
            raise AiUnavailable(f"{info['nombre']}: no se pudo ejecutar ({exc})") from None
        reply = proc.stdout
        if info["salida"] == "archivo" and os.path.exists(out_path):
            with open(out_path, encoding="utf-8") as fh:
                reply = fh.read()
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip().splitlines()[-1:] or [f"c\u00f3digo {proc.returncode}"]
        needs_auth = any(w in detail[0].lower() for w in ("login", "auth", "sesi\u00f3n", "401", "403", "credential"))
        hint = f" \u00bfIniciaste sesi\u00f3n? Ejecuta: {info['iniciar']}" if needs_auth else ""
        raise AiUnavailable(f"{info['nombre']}: {detail[0][:200]}{hint}")
    if not reply.strip():
        raise AiUnavailable(f"{info['nombre']}: respuesta vac\u00eda")
    return reply.strip()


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
        raise AiUnavailable(f"{url}: HTTP {exc.code}") from None
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise AiUnavailable(f"{url}: no responde ({getattr(exc, 'reason', exc)})") from None


# 1.x compatibility aliases
LOCALES, SUSCRIPCIONES, SUSCRIPCIONES_WEB = LOCAL_ENDPOINTS, SUBSCRIPTIONS, WEB_SUBSCRIPTIONS
NO_PERMITIDAS, PROVEEDORES, INCLUIDAS = DISALLOWED, PROVIDERS, BUNDLED_PATHS
SEGUNDOS_CLI, MAX_ARGUMENTO, _SIN_IA, AYUDA_SIN_IA = CLI_TIMEOUT, MAX_ARG_LEN, _NO_AI_RE, NO_AI_HELP
_plano, _cli, _url_local, _pedir = _flatten_messages, _run_cli, _local_url, _request_json
