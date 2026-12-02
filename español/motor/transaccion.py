"""Fachada: reexporta modules.repo.application.transaccion (API estable)."""
from modules.repo.application.transaccion import *  # noqa: F403
from modules.repo.application import transaccion as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
