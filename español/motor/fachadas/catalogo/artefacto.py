"""Fachada: reexporta modules.catalogo.application.artefacto (API estable)."""
from modules.catalogo.application.artefacto import *  # noqa: F403
from modules.catalogo.application import artefacto as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
