"""Fachada: reexporta modules.repo.application.protections (API estable)."""
import path_motor
from modules.repo.application import protections as _mod
path_motor.enlazar(__name__, _mod)
