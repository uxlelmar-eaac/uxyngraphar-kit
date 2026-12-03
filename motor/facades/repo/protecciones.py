"""Fachada: reexporta modules.repo.application.protecciones (API estable)."""
import path_motor
from modules.repo.application import protecciones as _mod
path_motor.enlazar(__name__, _mod)
