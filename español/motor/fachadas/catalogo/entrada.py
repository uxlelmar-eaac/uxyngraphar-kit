"""Fachada: reexporta modules.catalogo.application.entrada (API estable)."""
from modules.catalogo.application.entrada import *  # noqa: F403
from modules.catalogo.application import entrada as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
