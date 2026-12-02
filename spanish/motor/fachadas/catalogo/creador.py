"""Fachada: reexporta modules.catalogo.application.creador (API estable)."""
import path_motor
from modules.catalogo.application import creador as _mod
path_motor.enlazar(__name__, _mod)
