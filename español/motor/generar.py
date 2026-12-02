"""Fachada: reexporta modules.catalogo.application.generar (API estable)."""
from modules.catalogo.application.generar import *  # noqa: F403
from modules.catalogo.application import generar as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
