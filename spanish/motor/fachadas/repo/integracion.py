"""Fachada: reexporta modules.repo.application.integracion (API estable)."""
import path_motor
from modules.repo.application import integracion as _mod
path_motor.enlazar(__name__, _mod)
