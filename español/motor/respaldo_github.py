"""Fachada: reexporta modules.equipo.application.respaldo_github (API estable)."""
from modules.equipo.application.respaldo_github import *  # noqa: F403
from modules.equipo.application import respaldo_github as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
