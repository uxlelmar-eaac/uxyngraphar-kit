"""IA del Creador local (ADR 0013 y 0014): modelos de este equipo, tus suscripciones o la clave de tu cuenta.
- Locales: solo `http://127.0.0.1` / `localhost`. Nada sale del equipo y no hace falta clave.
- Suscripciones en este equipo (ADR 0014): el kit le pide la respuesta a la CLI oficial del proveedor (Claude Code,
  Codex, Copilot CLI, Qwen Code, Cursor CLI, Kimi Code CLI, OpenCode) con la sesión que ya tienes en ella. El kit nunca lee ni copia sus tokens: la
  suscripción no sale de tu ordenador. Cada una lleva su aviso honesto de términos (`SUSCRIPCIONES`).
  Gemini CLI se ofrece con riesgo alto: los términos de Google prohíben usarlo desde software de terceros.
- «servidor»: el kit pide `POST /me/ia/completar` con la sesión del equipo; el servidor usa tu clave o suscripción
  por defecto (cifrada allí, nunca llega a este equipo) y anota el uso en «IA y conexiones».
Las respuestas son texto: quien llama (panel) decide qué hacer con él; nunca se escribe nada sin que la persona acepte.
"""
from __future__ import annotations

from . import ia_local_base as _base
globals().update({k: v for k, v in vars(_base).items() if not k.startswith("__")})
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
SEGUNDOS_SONDEO = 1.5
SEGUNDOS_RESPUESTA = 180
MAX_CARACTERES = 200_000
LOCALES = {
    "ollama": os.environ.get("UXYNGRAPHAR_OLLAMA_URL", "http://127.0.0.1:11434"),
    "lmstudio": os.environ.get("UXYNGRAPHAR_LMSTUDIO_URL", "http://127.0.0.1:1234"),
}
NO_PERMITIDAS: dict[str, tuple[str, str]] = {}
PROVEEDORES = ("servidor", *LOCALES, *SUSCRIPCIONES)
INCLUIDAS = {
    "claude": (
        "~/.config/Claude/claude-code/*/*/claude",
        "~/Library/Application Support/Claude/claude-code/*/*/claude",
        "~/AppData/Roaming/Claude/claude-code/*/*/claude.exe",
        "~/.claude/local/claude",
        "~/.config/Claude/claude-code-vm/*/claude",
    ),
}
SEGUNDOS_CLI = 300
MAX_ARGUMENTO = 100_000
_SIN_IA = re.compile(r"a[ñn]ade una clave de ia|sin (ninguna )?clave de ia|no hay ninguna ia", re.IGNORECASE)
AYUDA_SIN_IA = (
    "uxyn necesita una IA. Opciones (no se compra ni se guarda nada desde aquí):\n"
    "  · Clave de IA en tu cuenta: en la web de uxyngraphar, Cuenta → IA y conexiones (se guarda cifrada en el servidor).\n"
    "  · Un modelo en este equipo, sin clave: Ollama (http://127.0.0.1:11434) o LM Studio (http://127.0.0.1:1234) "
    "con un modelo descargado.\n"
    "  · Tu suscripción con su CLI oficial instalada y la sesión iniciada: Claude Code, Codex, GitHub Copilot CLI, "
    "Qwen Code, Cursor CLI, Kimi Code CLI, OpenCode o Gemini CLI.\n"
    "Qué hay disponible ahora en este equipo: «uxyngraphar creador modelos» (y, en el panel, Conexiones).")
def _url_local(proveedor: str) -> str:
    url = LOCALES[proveedor].rstrip("/")
    host = urllib.parse.urlparse(url).hostname
    if urllib.parse.urlparse(url).scheme != "http" or host not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError(f"{proveedor}: solo se admiten direcciones locales (http://127.0.0.1:…)")
    return url
def _pedir(url: str, cuerpo: dict | None, segundos: float) -> dict:
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    pedido = urllib.request.Request(url, data=datos, method="POST" if datos else "GET",  # noqa: S310 - solo localhost
                                    headers={"Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(pedido, timeout=segundos) as r:  # noqa: S310 - solo localhost
            return json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        e.close()
        raise IaNoDisponible(f"{url}: HTTP {e.code}") from None
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise IaNoDisponible(f"{url}: no responde ({getattr(e, 'reason', e)})") from None
def modelos() -> list[dict]:
    """Modelos locales que responden ahora mismo y suscripciones con su CLI instalada: [{proveedor, modelo, ...}]."""
    salida = []
    try:
        for m in _pedir(_url_local("ollama") + "/api/tags", None, SEGUNDOS_SONDEO).get("models", []):
            if isinstance(m, dict) and isinstance(m.get("name"), str):
                salida.append({"proveedor": "ollama", "modelo": m["name"]})
    except (IaNoDisponible, ValueError):
        pass
    try:
        for m in _pedir(_url_local("lmstudio") + "/v1/models", None, SEGUNDOS_SONDEO).get("data", []):
            if isinstance(m, dict) and isinstance(m.get("id"), str):
                salida.append({"proveedor": "lmstudio", "modelo": m["id"]})
    except (IaNoDisponible, ValueError):
        pass
    salida += [{"proveedor": p, "modelo": "", "nombre": s["nombre"], "suscripcion": True, "riesgo": s["riesgo"]}
               for p, s in SUSCRIPCIONES.items() if ejecutable(s["cli"]) is not None]
    return salida
_SESIONES_LOGIN: dict[str, dict] = {}
INSTRUCCIONES_MEJORAR = (
    "Eres el asistente del Creador de uxyngraphar. Mejoras un archivo de un sistema de gobernanza (protocolo del kit). "
    "Devuelve SOLO el contenido completo del archivo mejorado, sin explicaciones ni bloques ```. Conserva el formato "
    "(Markdown o JSON válido), los identificadores, los marcadores de fichas y el frontmatter.")
INSTRUCCIONES_REVISAR = (
    "Eres revisor de sistemas de gobernanza de uxyngraphar. Lee los archivos y devuelve un informe breve en Markdown: "
    "«Problemas» (lo que impide usarlo bien) y «Sugerencias» (mejoras), cada punto con el archivo afectado.")
INSTRUCCIONES_FRAGMENTO = (
    "Eres el asistente del Creador de uxyngraphar. Mejoras UN fragmento de un archivo de un sistema de gobernanza para "
    "agentes de IA: más claro, concreto y comprobable. Devuelve SOLO el texto que sustituye al fragmento, sin "
    "explicaciones, comillas ni bloques ```. Conserva el idioma, el formato Markdown o JSON del fragmento y su extensión "
    "aproximada; no repitas el resto del archivo.")
from . import ia_local_estado as _estado
globals().update({k: v for k, v in vars(_estado).items() if not k.startswith("__")})

from . import ia_local_sesion as _sesion
globals().update({k: v for k, v in vars(_sesion).items() if not k.startswith("__")})
