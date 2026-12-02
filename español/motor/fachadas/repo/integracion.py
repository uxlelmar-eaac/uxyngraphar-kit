"""Fachada: reexporta modules.repo.application.integracion (API estable)."""
from modules.repo.application.integracion import *  # noqa: F403
from modules.repo.application import integracion as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
