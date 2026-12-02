"""Fachada: reexporta modules.equipo.application.conexiones (API estable)."""
from modules.equipo.application.conexiones import *  # noqa: F403
from modules.equipo.application import conexiones as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
