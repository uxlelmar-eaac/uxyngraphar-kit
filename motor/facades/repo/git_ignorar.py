"""Fachada: reexporta modules.repo.application.git_ignorar (API estable)."""
import path_motor
from modules.repo.application import git_ignorar as _mod
path_motor.enlazar(__name__, _mod)
