"""Fachada: reexporta modules.repo.application.repo (API estable)."""
from modules.repo.application.repo import *  # noqa: F403
from modules.repo.application import repo as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
