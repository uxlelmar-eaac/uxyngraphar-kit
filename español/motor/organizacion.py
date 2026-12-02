"""Fachada: reexporta modules.equipo.application.organizacion (API estable)."""
from modules.equipo.application.organizacion import *  # noqa: F403
from modules.equipo.application import organizacion as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
