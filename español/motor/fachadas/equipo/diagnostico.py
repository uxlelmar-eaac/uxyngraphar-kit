"""Fachada: reexporta modules.equipo.application.diagnostico (API estable)."""
from modules.equipo.application.diagnostico import *  # noqa: F403
from modules.equipo.application import diagnostico as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
