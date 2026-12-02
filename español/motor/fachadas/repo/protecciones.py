"""Fachada: reexporta modules.repo.application.protecciones (API estable)."""
from modules.repo.application.protecciones import *  # noqa: F403
from modules.repo.application import protecciones as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
