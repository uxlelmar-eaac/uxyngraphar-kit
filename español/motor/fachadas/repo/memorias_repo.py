"""Fachada: reexporta modules.repo.application.memorias_repo (API estable)."""
from modules.repo.application.memorias_repo import *  # noqa: F403
from modules.repo.application import memorias_repo as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
