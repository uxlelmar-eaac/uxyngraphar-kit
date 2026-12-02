"""Fachada: reexporta modules.catalogo.application.publicacion (API estable)."""
from modules.catalogo.application.publicacion import *  # noqa: F403
from modules.catalogo.application import publicacion as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
