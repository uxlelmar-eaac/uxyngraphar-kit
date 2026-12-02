"""Fachada: reexporta modules.equipo.application.auditoria (API estable)."""
from modules.equipo.application.auditoria import *  # noqa: F403
from modules.equipo.application import auditoria as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
