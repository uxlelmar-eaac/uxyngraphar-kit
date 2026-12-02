"""Fachada: reexporta modules.catalogo.application.completado (API estable)."""
import path_motor
from modules.catalogo.application import completado as _mod
path_motor.enlazar(__name__, _mod)
