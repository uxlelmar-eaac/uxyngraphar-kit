"""Fachada: reexporta modules.equipo.application.flujos_guardados (API estable)."""
from modules.equipo.application.flujos_guardados import *  # noqa: F403
from modules.equipo.application import flujos_guardados as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
