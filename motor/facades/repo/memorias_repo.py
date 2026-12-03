"""Fachada: reexporta modules.repo.application.repo_memories (API estable)."""
import path_motor
from modules.repo.application import repo_memories as _mod
path_motor.enlazar(__name__, _mod)
