"""Fachada: reexporta modules.catalogo.application.especificacion (API estable)."""
import path_motor
from modules.catalogo.application import especificacion as _mod
path_motor.enlazar(__name__, _mod)
