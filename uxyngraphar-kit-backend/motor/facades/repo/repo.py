"""Fachada: reexporta modules.repo.application.repo (API estable)."""
import path_motor
from modules.repo.application import repo as _mod
path_motor.enlazar(__name__, _mod)
