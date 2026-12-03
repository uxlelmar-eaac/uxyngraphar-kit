"""Fachada: reexporta modules.catalog.application.completado (API estable)."""
import path_motor
from modules.catalog.application import completado as _mod
path_motor.enlazar(__name__, _mod)
