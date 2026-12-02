"""Fachada: reexporta modules.catalogo.application.creador (API estable)."""
from modules.catalogo.application.creador import *  # noqa: F403
from modules.catalogo.application import creador as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
