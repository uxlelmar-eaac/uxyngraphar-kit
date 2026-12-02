"""Fachada: reexporta modules.catalogo.application.mis_sistemas (API estable)."""
from modules.catalogo.application.mis_sistemas import *  # noqa: F403
from modules.catalogo.application import mis_sistemas as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
