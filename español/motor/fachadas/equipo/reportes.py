"""Fachada: reexporta modules.equipo.application.reportes (API estable)."""
from modules.equipo.application.reportes import *  # noqa: F403
from modules.equipo.application import reportes as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
