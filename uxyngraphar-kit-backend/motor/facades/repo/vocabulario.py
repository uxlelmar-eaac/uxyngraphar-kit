"""Fachada: reexporta modules.repo.application.vocabulary (API estable)."""
import path_motor
from modules.repo.application import vocabulary as _mod
path_motor.enlazar(__name__, _mod)
