"""Fachada: reexporta modules.equipo.application.mcp_servidor (API estable)."""
from modules.equipo.application.mcp_servidor import *  # noqa: F403
from modules.equipo.application import mcp_servidor as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
