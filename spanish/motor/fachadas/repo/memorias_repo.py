"""Fachada: reexporta modules.repo.application.memorias_repo (API estable)."""
import path_motor
from modules.repo.application import memorias_repo as _mod
path_motor.enlazar(__name__, _mod)
