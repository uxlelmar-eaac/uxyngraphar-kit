"""Fachada: reexporta modules.catalog.application.especificacion (API estable)."""
import path_motor
from modules.catalog.application import especificacion as _mod
path_motor.enlazar(__name__, _mod)
