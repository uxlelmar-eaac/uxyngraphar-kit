"""Fachada: reexporta modules.catalogo.application.piezas (API estable)."""
from modules.catalogo.application.piezas import *  # noqa: F403
from modules.catalogo.application import piezas as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
