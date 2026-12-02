"""Fachada: reexporta modules.equipo.application.desinstalacion (API estable)."""
from modules.equipo.application.desinstalacion import *  # noqa: F403
from modules.equipo.application import desinstalacion as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
