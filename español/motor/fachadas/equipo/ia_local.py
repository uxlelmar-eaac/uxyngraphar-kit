"""Fachada: reexporta modules.equipo.application.ia_local (API estable)."""
from modules.equipo.application.ia_local import *  # noqa: F403
from modules.equipo.application import ia_local as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
