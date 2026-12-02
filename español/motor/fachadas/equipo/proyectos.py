"""Fachada: reexporta modules.equipo.application.proyectos (API estable)."""
from modules.equipo.application.proyectos import *  # noqa: F403
from modules.equipo.application import proyectos as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
