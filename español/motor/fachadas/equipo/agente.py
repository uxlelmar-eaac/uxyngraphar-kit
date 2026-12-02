"""Fachada: reexporta modules.equipo.application.agente (API estable)."""
from modules.equipo.application.agente import *  # noqa: F403
from modules.equipo.application import agente as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
