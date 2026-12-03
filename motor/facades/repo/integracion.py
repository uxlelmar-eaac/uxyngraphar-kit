"""Fachada: reexporta modules.repo.application.integration (API estable)."""
import path_motor
from modules.repo.application import integration as _mod
path_motor.enlazar(__name__, _mod)
