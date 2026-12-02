"""Fachada: reexporta modules.equipo.application.andamiaje (API estable)."""
from modules.equipo.application.andamiaje import *  # noqa: F403
from modules.equipo.application import andamiaje as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
