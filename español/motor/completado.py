"""Fachada: reexporta modules.catalogo.application.completado (API estable)."""
from modules.catalogo.application.completado import *  # noqa: F403
from modules.catalogo.application import completado as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
