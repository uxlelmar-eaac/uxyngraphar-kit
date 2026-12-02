"""Fachada: reexporta modules.catalogo.application.generar (API estable)."""
import path_motor
from modules.catalogo.application import generar as _mod
path_motor.enlazar(__name__, _mod)
