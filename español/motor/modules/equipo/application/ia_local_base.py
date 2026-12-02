"""Constantes y utilidades compartidas de IA local."""
from __future__ import annotations

from __future__ import annotations
import contextlib
import glob
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import webbrowser
import remoto

SUSCRIPCIONES = {
    "claude": {
        "nombre": "Claude Code", "planes": "Claude Pro o Max", "cli": "claude", "iniciar": "claude  (luego /login)",
        "orden_login": ["claude", "auth", "login"],
        "url_claves": "https://console.anthropic.com/settings/keys",
        "url_instalar": "https://code.claude.com/docs/en/overview",
        "orden": ["claude", "-p", "--output-format", "text"], "salida": "stdout", "riesgo": "medio",
        "aviso": ("Anthropic solo permite el inicio de sesión de Pro y Max dentro de Claude Code y Claude.ai. Aquí es tu "
                  "Claude Code quien habla con Anthropic (en modo no interactivo, `claude -p`) y gasta de tu plan; el kit "
                  "nunca toca tus tokens. Si quieres evitar cualquier duda, usa una clave de API de Anthropic en tu cuenta."),
    },
    "codex": {
        "nombre": "Codex", "planes": "ChatGPT Go, Plus o Pro", "cli": "codex", "iniciar": "codex login",
        "orden_login": ["codex", "login"],
        "url_claves": "https://platform.openai.com/api-keys",
        "url_instalar": "https://developers.openai.com/codex/cli",
        "orden": ["codex", "exec", "--skip-git-repo-check", "--sandbox", "read-only", "--output-last-message",
                  "{salida}", "-"], "salida": "archivo", "riesgo": "bajo",
        "aviso": ("OpenAI deja usar tu plan de ChatGPT en proyectos locales con «Sign in with ChatGPT». Aquí es tu Codex "
                  "quien hace la llamada en tu equipo y gasta de los límites de tu plan."),
    },
    "copilot": {
        "nombre": "GitHub Copilot CLI", "planes": "Copilot Pro, Pro+ o Business", "cli": "copilot",
        "iniciar": "copilot login", "orden_login": ["copilot", "login"],
        "url_claves": "https://github.com/settings/copilot",
        "url_instalar": "https://docs.github.com/en/copilot/how-tos/copilot-cli",
        "orden": ["copilot", "-p", "{texto}", "--silent"], "salida": "stdout",
        "riesgo": "medio",
        "aviso": ("GitHub solo tiene un acuerdo formal para usar Copilot desde OpenCode. Aquí es tu Copilot CLI oficial quien "
                  "responde, con tu sesión y en tu equipo, y gasta tus peticiones premium. Si quieres evitar cualquier "
                  "duda, usa una clave de API."),
    },
    "qwen": {
        "nombre": "Qwen Code", "planes": "Alibaba Cloud Coding Plan", "cli": "qwen", "iniciar": "qwen  (luego /auth)",
        "orden_login": ["qwen"],
        "url_claves": "https://modelstudio.console.alibabacloud.com",
        "url_instalar": "https://github.com/QwenLM/qwen-code",
        "orden": ["qwen", "-p", "Responde a lo que llega por la entrada estándar."], "salida": "stdout",
        "riesgo": "bajo",
        "aviso": ("El acceso gratuito con Qwen OAuth cerró el 15 de abril de 2026: configura en Qwen Code la clave de tu "
                  "Coding Plan (empieza por «sk-sp-»), pensada para herramientas de programación."),
    },
    "cursor": {
        "nombre": "Cursor CLI", "planes": "Cursor Pro, Pro+, Ultra o Teams", "cli": "cursor-agent",
        "iniciar": "cursor-agent login", "orden_login": ["cursor-agent", "login"],
        "url_claves": "https://cursor.com/dashboard",
        "url_instalar": "https://docs.cursor.com/en/cli/overview",
        "orden": ["cursor-agent", "-p", "--output-format", "text", "{texto}"],
        "salida": "stdout", "riesgo": "bajo",
        "aviso": ("Cursor ofrece su CLI para usarla en scripts y en modo no interactivo (`-p`). Aquí es tu Cursor CLI oficial "
                  "quien responde, con tu sesión y en tu equipo, y gasta del uso incluido en tu plan."),
    },
    "kimi": {
        "nombre": "Kimi Code CLI", "planes": "Kimi Code (Plus, Pro o Max)", "cli": "kimi",
        "iniciar": "kimi  (luego /login)", "orden_login": ["kimi", "login"],
        "url_claves": "https://www.kimi.com/code",
        "url_instalar": "https://www.kimi.com/code",
        "orden": ["kimi", "-p", "{texto}", "--output-format", "text"],
        "salida": "stdout", "riesgo": "bajo",
        "aviso": ("El plan de Kimi Code está pensado para agentes de programación. Aquí es tu Kimi CLI oficial quien responde "
                  "en tu equipo y gasta de la cuota de tu plan."),
    },
    "opencode": {
        "nombre": "OpenCode", "planes": "Copilot (acuerdo formal), OpenCode Zen o tus planes con clave", "cli": "opencode",
        "iniciar": "opencode auth login", "orden_login": ["opencode", "auth", "login"],
        "url_claves": "https://opencode.ai/docs",
        "url_instalar": "https://opencode.ai/docs",
        "orden": ["opencode", "run", "{texto}"], "salida": "stdout", "riesgo": "bajo",
        "aviso": ("OpenCode es la vía que GitHub aprueba formalmente para usar Copilot, y también admite OpenCode Zen y los "
                  "planes con clave (GLM, Kimi, MiniMax, Qwen). Responde con el proveedor y modelo por defecto que "
                  "configuraste en OpenCode, en tu equipo y gastando de ese plan."),
    },
    "gemini": {
        "nombre": "Gemini CLI", "planes": "Google AI Pro o Ultra", "cli": "gemini", "iniciar": "gemini  (luego /auth)",
        "orden_login": ["gemini"],
        "url_claves": "https://aistudio.google.com/app/apikey",
        "url_instalar": "https://github.com/google-gemini/gemini-cli",
        "orden": ["gemini", "-p", "{texto}"], "salida": "stdout", "riesgo": "alto",
        "aviso": ("Los términos de Antigravity y Gemini CLI prohíben usarlos desde software de terceros, aunque sea "
                  "envolviendo su CLI, y Google ha suspendido cuentas de Google por ello. Aquí es tu Gemini CLI oficial quien "
                  "responde, con tu sesión y en tu equipo, pero úsalo bajo tu propio riesgo. Para evitarlo, usa una clave de "
                  "Google AI Studio en tu cuenta."),
    },
}

SUSCRIPCIONES_WEB = (
    {"id": "deepseek", "nombre": "DeepSeek", "planes": "Saldo prepagado de DeepSeek Platform (la web es gratuita)",
     "riesgo": "bajo", "url_claves": "https://platform.deepseek.com/api_keys",
     "aviso": "DeepSeek no vende un plan mensual: abre DeepSeek Platform, copia tu clave y pégala en tu cuenta de uxyngraphar."},
    {"id": "glm", "nombre": "GLM (Z.ai)", "planes": "GLM Coding Plan Lite, Pro o Max",
     "riesgo": "bajo", "url_claves": "https://z.ai/manage-apikey/apikey-list",
     "aviso": "Tu plan de Z.ai incluye una clave para herramientas de programación. Ábrela y pégala en tu cuenta."},
    {"id": "minimax", "nombre": "MiniMax", "planes": "MiniMax Token Plan o M Plan",
     "riesgo": "bajo", "url_claves": "https://platform.minimax.io/user-center/basic-information",
     "aviso": "Copia la clave de tu plan en MiniMax y pégala en tu cuenta para usarla en el Creador."},
    {"id": "ollama", "nombre": "Ollama Cloud", "planes": "Ollama Free, Pro o Max (modelos en la nube)",
     "riesgo": "bajo", "url_claves": "https://ollama.com/settings/keys",
     "aviso": "Abre tus claves de Ollama Cloud y pégala en tu cuenta. Los modelos locales se usan aquí sin clave."},
    {"id": "supergrok", "nombre": "SuperGrok / xAI", "planes": "SuperGrok, X Premium+ o clave de xAI",
     "riesgo": "medio", "url_claves": "https://console.x.ai",
     "aviso": "Abre la consola de xAI para crear tu clave o conéctalo con OAuth desde tu cuenta web de uxyngraphar."},
    {"id": "openrouter", "nombre": "OpenRouter", "planes": "Un solo acceso a cientos de modelos (PKCE o clave)",
     "riesgo": "bajo", "url_claves": "https://openrouter.ai/keys",
     "aviso": "Puedes conectar OpenRouter en un clic desde tu cuenta web o copiando tu clave desde aquí."},
)

def ayuda_sin_ia(mensaje: str) -> str:
    """Las opciones concretas cuando el error es que no hay ninguna IA; vacío si el error es otro."""
    return AYUDA_SIN_IA if _SIN_IA.search(str(mensaje or "")) else ""

class IaNoDisponible(remoto.SinServidor):
    """El proveedor elegido no responde o rechazó la petición."""

def _version_ruta(ruta: str) -> tuple[int, ...]:
    """La versión que aparece en la ruta (p. ej. `.../claude-code/2.1.325/...` → (2, 1, 325)); () si no hay."""
    for parte in reversed(re.split(r"[\\/]", ruta)):
        if re.fullmatch(r"\d+(\.\d+)+", parte):
            return tuple(int(n) for n in parte.split("."))
    return ()

def ejecutable(cli: str) -> str | None:
    """Ruta de la CLI: la del PATH o, si no está, la que trae dentro su app de escritorio (`INCLUIDAS`)."""
    from . import ia_local as publico
    exe = shutil.which(cli)
    if exe is not None:
        return exe
    for patron in publico.INCLUIDAS.get(cli, ()):
        candidatos = [r for r in glob.glob(os.path.expanduser(patron))
                      if os.path.isfile(r) and (os.name == "nt" or os.access(r, os.X_OK))]
        if candidatos:
            return max(candidatos, key=lambda r: (_version_ruta(r), r))
    return None

_ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]|\x1b\][^\x07]*\x07")

_URL_RE = re.compile(r"https://[^\s\"'<>)\]]+")

_CODIGO_RE = re.compile(r"\b[A-Z0-9]{4,5}-[A-Z0-9]{4,5}\b")

_BLOQUEO_LOGIN = threading.Lock()
_SESIONES_LOGIN: dict[str, dict] = {}

SEGUNDOS_LOGIN = 300


def _snapshot_login(sesion: dict) -> dict:
    return {
        "id": sesion["id"],
        "proveedor": sesion["proveedor"],
        "nombre": sesion["nombre"],
        "estado": sesion["estado"],
        "url": sesion["url"],
        "codigo": sesion["codigo"],
        "salida": list(sesion["salida"]),
        "comando": sesion["comando"],
        "url_claves": sesion["url_claves"],
        "error": sesion["error"],
    }


from .ia_local_estado import AYUDA_SIN_IA, INCLUIDAS, _SIN_IA  # noqa: E402

