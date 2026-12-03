"""Fachada: reexporta modules.repo.application.vocabulario (API estable)."""
import path_motor
from modules.repo.application import vocabulario as _mod
path_motor.enlazar(__name__, _mod)
