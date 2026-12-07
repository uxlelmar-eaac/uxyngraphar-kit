"""Shared constants, CLI subscription metadata, and helpers for local AI."""
from __future__ import annotations

import glob
import os
import re
import shutil
import threading

import remoto as remote

SUBSCRIPTIONS = {
    "claude": {
        "nombre": "Claude Code", "planes": "Claude Pro o Max", "cli": "claude", "iniciar": "claude  (luego /login)",
        "orden_login": ["claude", "auth", "login"],
        "url_claves": "https://console.anthropic.com/settings/keys",
        "url_instalar": "https://code.claude.com/docs/en/overview",
        "orden": ["claude", "-p", "--output-format", "text"], "salida": "stdout", "riesgo": "medio",
        "aviso": ("Anthropic solo permite el inicio de sesi\u00f3n de Pro y Max dentro de Claude Code y Claude.ai. Aqu\u00ed es tu "
                  "Claude Code quien habla con Anthropic (en modo no interactivo, `claude -p`) y gasta de tu plan; el kit "
                  "nunca toca tus tokens. Si quieres evitar cualquier duda, usa una clave de API de Anthropic en tu cuenta."),
    },
    "codex": {
        "nombre": "Codex", "planes": "ChatGPT Go, Plus o Pro", "cli": "codex", "iniciar": "codex login",
        "orden_login": ["codex", "login"],
        "url_claves": "https://platform.openai.com/api-keys",
        "url_instalar": "https://developers.openai.com/codex/cli",
        "orden": ["codex", "exec", "--skip-git-repo-check", "--sandbox", "read-only", "--output-last-message", "{salida}", "-"],
        "salida": "archivo", "riesgo": "bajo",
        "aviso": ("OpenAI deja usar tu plan de ChatGPT en proyectos locales con \u00abSign in with ChatGPT\u00bb. Aqu\u00ed es tu Codex "
                  "quien hace la llamada en tu equipo y gasta de los l\u00edmites de tu plan."),
    },
    "copilot": {
        "nombre": "GitHub Copilot CLI", "planes": "Copilot Pro, Pro+ o Business", "cli": "copilot",
        "iniciar": "copilot login", "orden_login": ["copilot", "login"],
        "url_claves": "https://github.com/settings/copilot",
        "url_instalar": "https://docs.github.com/en/copilot/how-tos/copilot-cli",
        "orden": ["copilot", "-p", "{texto}", "--silent"], "salida": "stdout", "riesgo": "medio",
        "aviso": ("GitHub solo tiene un acuerdo formal para usar Copilot desde OpenCode. Aqu\u00ed es tu Copilot CLI oficial quien "
                  "responde, con tu sesi\u00f3n y en tu equipo, y gasta tus peticiones premium. Si quieres evitar cualquier "
                  "duda, usa una clave de API."),
    },
    "qwen": {
        "nombre": "Qwen Code", "planes": "Alibaba Cloud Coding Plan", "cli": "qwen", "iniciar": "qwen  (luego /auth)",
        "orden_login": ["qwen"],
        "url_claves": "https://modelstudio.console.alibabacloud.com",
        "url_instalar": "https://github.com/QwenLM/qwen-code",
        "orden": ["qwen", "-p", "Responde a lo que llega por la entrada est\u00e1ndar."], "salida": "stdout", "riesgo": "bajo",
        "aviso": ("El acceso gratuito con Qwen OAuth cerr\u00f3 el 15 de abril de 2026: configura en Qwen Code la clave de tu "
                  "Coding Plan (empieza por \u00absk-sp-\u00bb), pensada para herramientas de programaci\u00f3n."),
    },
    "cursor": {
        "nombre": "Cursor CLI", "planes": "Cursor Pro, Pro+, Ultra o Teams", "cli": "cursor-agent",
        "iniciar": "cursor-agent login", "orden_login": ["cursor-agent", "login"],
        "url_claves": "https://cursor.com/dashboard",
        "url_instalar": "https://docs.cursor.com/en/cli/overview",
        "orden": ["cursor-agent", "-p", "--output-format", "text", "{texto}"],
        "salida": "stdout", "riesgo": "bajo",
        "aviso": ("Cursor ofrece su CLI para usarla en scripts y en modo no interactivo (`-p`). Aqu\u00ed es tu Cursor CLI oficial "
                  "quien responde, con tu sesi\u00f3n y en tu equipo, y gasta del uso incluido en tu plan."),
    },
    "kimi": {
        "nombre": "Kimi Code CLI", "planes": "Kimi Code (Plus, Pro o Max)", "cli": "kimi",
        "iniciar": "kimi  (luego /login)", "orden_login": ["kimi", "login"],
        "url_claves": "https://www.kimi.com/code",
        "url_instalar": "https://www.kimi.com/code",
        "orden": ["kimi", "-p", "{texto}", "--output-format", "text"],
        "salida": "stdout", "riesgo": "bajo",
        "aviso": ("El plan de Kimi Code est\u00e1 pensado para agentes de programaci\u00f3n. Aqu\u00ed es tu Kimi CLI oficial quien responde "
                  "en tu equipo y gasta de la cuota de tu plan."),
    },
    "opencode": {
        "nombre": "OpenCode", "planes": "Copilot (acuerdo formal), OpenCode Zen o tus planes con clave", "cli": "opencode",
        "iniciar": "opencode auth login", "orden_login": ["opencode", "auth", "login"],
        "url_claves": "https://opencode.ai/docs",
        "url_instalar": "https://opencode.ai/docs",
        "orden": ["opencode", "run", "{texto}"], "salida": "stdout", "riesgo": "bajo",
        "aviso": ("OpenCode es la v\u00eda que GitHub aprueba formalmente para usar Copilot, y tambi\u00e9n admite OpenCode Zen y los "
                  "planes con clave (GLM, Kimi, MiniMax, Qwen). Responde con el proveedor y modelo por defecto que "
                  "configuraste en OpenCode, en tu equipo y gastando de ese plan."),
    },
    "gemini": {
        "nombre": "Gemini CLI", "planes": "Google AI Pro o Ultra", "cli": "gemini", "iniciar": "gemini  (luego /auth)",
        "orden_login": ["gemini"],
        "url_claves": "https://aistudio.google.com/app/apikey",
        "url_instalar": "https://github.com/google-gemini/gemini-cli",
        "orden": ["gemini", "-p", "{texto}"], "salida": "stdout", "riesgo": "alto",
        "aviso": ("Los t\u00e9rminos de Antigravity y Gemini CLI proh\u00edben usarlos desde software de terceros, aunque sea "
                  "envolviendo su CLI, y Google ha suspendido cuentas de Google por ello. Aqu\u00ed es tu Gemini CLI oficial quien "
                  "responde, con tu sesi\u00f3n y en tu equipo, pero \u00fasalo bajo tu propio riesgo. Para evitarlo, usa una clave de "
                  "Google AI Studio en tu cuenta."),
    },
}

WEB_SUBSCRIPTIONS = (
    {"id": "deepseek", "nombre": "DeepSeek", "planes": "Saldo prepagado de DeepSeek Platform (la web es gratuita)",
     "riesgo": "bajo", "url_claves": "https://platform.deepseek.com/api_keys",
     "aviso": "DeepSeek no vende un plan mensual: abre DeepSeek Platform, copia tu clave y p\u00e9gala en tu cuenta de uxyngraphar."},
    {"id": "glm", "nombre": "GLM (Z.ai)", "planes": "GLM Coding Plan Lite, Pro o Max",
     "riesgo": "bajo", "url_claves": "https://z.ai/manage-apikey/apikey-list",
     "aviso": "Tu plan de Z.ai incluye una clave para herramientas de programaci\u00f3n. \u00c1brela y p\u00e9gala en tu cuenta."},
    {"id": "minimax", "nombre": "MiniMax", "planes": "MiniMax Token Plan o M Plan",
     "riesgo": "bajo", "url_claves": "https://platform.minimax.io/user-center/basic-information",
     "aviso": "Copia la clave de tu plan en MiniMax y p\u00e9gala en tu cuenta para usarla en el Creador."},
    {"id": "ollama", "nombre": "Ollama Cloud", "planes": "Ollama Free, Pro o Max (modelos en la nube)",
     "riesgo": "bajo", "url_claves": "https://ollama.com/settings/keys",
     "aviso": "Abre tus claves de Ollama Cloud y p\u00e9gala en tu cuenta. Los modelos locales se usan aqu\u00ed sin clave."},
    {"id": "supergrok", "nombre": "SuperGrok / xAI", "planes": "SuperGrok, X Premium+ o clave de xAI",
     "riesgo": "medio", "url_claves": "https://console.x.ai",
     "aviso": "Abre la consola de xAI para crear tu clave o con\u00e9ctalo con OAuth desde tu cuenta web de uxyngraphar."},
    {"id": "openrouter", "nombre": "OpenRouter", "planes": "Un solo acceso a cientos de modelos (PKCE o clave)",
     "riesgo": "bajo", "url_claves": "https://openrouter.ai/keys",
     "aviso": "Puedes conectar OpenRouter en un clic desde tu cuenta web o copiando tu clave desde aqu\u00ed."},
)

_ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]|\x1b\][^\x07]*\x07")
_URL_RE = re.compile(r"https://[^\s\"'<>)\]]+")
_CODE_RE = re.compile(r"\b[A-Z0-9]{4,5}-[A-Z0-9]{4,5}\b")
_LOGIN_LOCK = threading.Lock()
_LOGIN_SESSIONS: dict[str, dict] = {}
LOGIN_TIMEOUT = 300


def no_ai_help(message: str) -> str:
    """Return AI setup guidance when an error indicates no AI is configured."""
    return AYUDA_SIN_IA if _SIN_IA.search(str(message or "")) else ""


class AiUnavailable(remote.SinServidor):
    """Chosen AI provider did not respond or rejected the request."""


def _path_version(path: str) -> tuple[int, ...]:
    """Extract numeric version tuple from a bundled binary path, or ()."""
    for part in reversed(re.split(r"[\\/]", path)):
        if re.fullmatch(r"\d+(\.\d+)+", part):
            return tuple(int(n) for n in part.split("."))
    return ()


def find_executable(cli: str) -> str | None:
    """Locate CLI binary in PATH or inside bundled desktop app directories."""
    from . import local_ai as public

    exe = shutil.which(cli)
    if exe is not None:
        return exe
    for pattern in public.INCLUIDAS.get(cli, ()):
        candidates = [
            p for p in glob.glob(os.path.expanduser(pattern))
            if os.path.isfile(p) and (os.name == "nt" or os.access(p, os.X_OK))
        ]
        if candidates:
            return max(candidates, key=lambda p: (_path_version(p), p))
    return None


def _login_snapshot(session: dict) -> dict:
    return {
        "id": session["id"], "proveedor": session["proveedor"], "nombre": session["nombre"],
        "estado": session["estado"], "url": session["url"], "codigo": session["codigo"],
        "salida": list(session["salida"]), "comando": session["comando"],
        "url_claves": session["url_claves"], "error": session["error"],
    }


# 1.x compatibility aliases (defined before provider import to avoid circular ImportError)
SUSCRIPCIONES, SUSCRIPCIONES_WEB = SUBSCRIPTIONS, WEB_SUBSCRIPTIONS
ayuda_sin_ia, IaNoDisponible, _version_ruta, ejecutable = no_ai_help, AiUnavailable, _path_version, find_executable
_CODIGO_RE, _BLOQUEO_LOGIN, _SESIONES_LOGIN, SEGUNDOS_LOGIN = _CODE_RE, _LOGIN_LOCK, _LOGIN_SESSIONS, LOGIN_TIMEOUT
_snapshot_login = _login_snapshot

from .local_ai_providers import AYUDA_SIN_IA, INCLUIDAS, _SIN_IA  # noqa: E402, F401
