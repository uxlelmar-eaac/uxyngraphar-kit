"""Fachada: reexporta modules.equipo.application.quitar_proyecto (API estable)."""
from modules.equipo.application.quitar_proyecto import *  # noqa: F403
from modules.equipo.application import quitar_proyecto as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
