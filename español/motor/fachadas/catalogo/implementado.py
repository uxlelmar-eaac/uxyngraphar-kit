"""Fachada: reexporta modules.catalogo.application.implementado (API estable)."""
from modules.catalogo.application.implementado import *  # noqa: F403
from modules.catalogo.application import implementado as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
