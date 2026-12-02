"""Fachada: reexporta modules.repo.application.git_ignorar (API estable)."""
from modules.repo.application.git_ignorar import *  # noqa: F403
from modules.repo.application import git_ignorar as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
