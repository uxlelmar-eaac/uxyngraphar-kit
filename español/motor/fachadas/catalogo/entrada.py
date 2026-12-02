"""Fachada: reexporta modules.catalogo.application.entrada (API estable)."""
import path_motor
from modules.catalogo.application import entrada as _mod
path_motor.enlazar(__name__, _mod)
