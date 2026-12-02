"""Fachada: reexporta modules.catalogo.application.importar (API estable)."""
from modules.catalogo.application.importar import *  # noqa: F403
from modules.catalogo.application import importar as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
