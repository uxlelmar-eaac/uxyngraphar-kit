"""Fachada: reexporta modules.catalogo.application.generador (API estable)."""
from modules.catalogo.application.generador import *  # noqa: F403
from modules.catalogo.application import generador as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
