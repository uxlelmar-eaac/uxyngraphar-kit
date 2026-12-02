"""Fachada: reexporta modules.catalogo.application.especificacion (API estable)."""
from modules.catalogo.application.especificacion import *  # noqa: F403
from modules.catalogo.application import especificacion as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
