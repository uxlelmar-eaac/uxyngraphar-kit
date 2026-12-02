"""Fachada: reexporta modules.catalogo.application.catalogo (API estable)."""
from modules.catalogo.application.catalogo import *  # noqa: F403
from modules.catalogo.application import catalogo as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
