"""Fachada: reexporta modules.repo.application.vocabulario (API estable)."""
from modules.repo.application.vocabulario import *  # noqa: F403
from modules.repo.application import vocabulario as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
