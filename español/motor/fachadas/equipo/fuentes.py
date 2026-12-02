"""Fachada: reexporta modules.equipo.application.fuentes (API estable)."""
from modules.equipo.application.fuentes import *  # noqa: F403
from modules.equipo.application import fuentes as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
