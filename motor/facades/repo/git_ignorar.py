"""Fachada: reexporta modules.repo.application.git_ignore (API estable)."""
import path_motor
from modules.repo.application import git_ignore as _mod
path_motor.enlazar(__name__, _mod)
