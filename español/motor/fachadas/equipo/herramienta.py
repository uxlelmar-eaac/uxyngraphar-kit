"""Fachada: reexporta modules.equipo.application.herramienta (API estable)."""
from modules.equipo.application.herramienta import *  # noqa: F403
from modules.equipo.application import herramienta as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
