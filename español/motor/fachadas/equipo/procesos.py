"""Fachada: reexporta modules.equipo.application.procesos (API estable)."""
from modules.equipo.application.procesos import *  # noqa: F403
from modules.equipo.application import procesos as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
