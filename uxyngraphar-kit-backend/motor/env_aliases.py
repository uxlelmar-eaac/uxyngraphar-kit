"""Canonical English UXYNGRAPHAR_* environment variables with Spanish 1.x aliases."""

from __future__ import annotations

import os

# Canonical EN -> legacy ES alias (None when unchanged).
ENV_ALIASES: dict[str, str | None] = {
    "UXYNGRAPHAR_LANG": None,
    "UXYNGRAPHAR_I18N_STRICT": None,
    "UXYNGRAPHAR_MCP_LEGACY_TOOLS": None,
    "UXYNGRAPHAR_HOME": None,
    "UXYNGRAPHAR_BIN": None,
    "UXYNGRAPHAR_TOKEN": None,
    "UXYNGRAPHAR_WEB": None,
    "UXYNGRAPHAR_PANEL_TOKEN": None,
    "UXYNGRAPHAR_GITHUB_API": None,
    "UXYNGRAPHAR_GITHUB_TOKEN": None,
    "UXYNGRAPHAR_LMSTUDIO_URL": None,
    "UXYNGRAPHAR_OLLAMA_URL": None,
    "UXYNGRAPHAR_CATALOG": "UXYNGRAPHAR_CATALOGO",
    "UXYNGRAPHAR_OFFLINE": "UXYNGRAPHAR_SIN_RED",
    "UXYNGRAPHAR_CONSOLE": "UXYNGRAPHAR_CONSOLA",
    "UXYNGRAPHAR_NO_SHORTCUTS": "UXYNGRAPHAR_SIN_ACCESOS",
    "UXYNGRAPHAR_NO_PATH": "UXYNGRAPHAR_SIN_PATH",
    "UXYNGRAPHAR_NO_SIGNATURE": "UXYNGRAPHAR_SIN_FIRMA",
    "UXYNGRAPHAR_NO_INTEGRATION": "UXYNGRAPHAR_SIN_INTEGRACION",
    "UXYNGRAPHAR_NO_AUTO_BACKUP": "UXYNGRAPHAR_SIN_RESPALDO_AUTO",
    "UXYNGRAPHAR_AGENT": "UXYNGRAPHAR_AGENTE",
    "UXYNGRAPHAR_AGENTS_HOME": "UXYNGRAPHAR_INICIO_AGENTES",
    "UXYNGRAPHAR_LAUNCHER": "UXYNGRAPHAR_LANZADOR",
    "UXYNGRAPHAR_PANEL_SESSION": "UXYNGRAPHAR_PANEL_SESION",
    "UXYNGRAPHAR_PROJECT": "UXYNGRAPHAR_PROYECTO",
    "UXYNGRAPHAR_SERVER": "UXYNGRAPHAR_SERVIDOR",
    "UXYNGRAPHAR_BASE_URL": "UXYNGRAPHAR_URL_BASE",
    "UXYNGRAPHAR_UXYN_NO_STREAM": "UXYNGRAPHAR_UXYN_SIN_STREAM",
}


def env_get(canonical: str, legacy: str | None = None, default: str = "") -> str:
    """Return canonical EN env var value if set, else legacy ES alias, else default."""
    val = os.environ.get(canonical)
    if val is not None and val != "":
        return val
    alias = legacy if legacy is not None else ENV_ALIASES.get(canonical)
    if alias:
        val_es = os.environ.get(alias)
        if val_es is not None and val_es != "":
            return val_es
    return default


def env_bool(canonical: str, legacy: str | None = None) -> bool:
    raw = env_get(canonical, legacy, "").strip().lower()
    return raw not in ("", "0", "false", "no")
