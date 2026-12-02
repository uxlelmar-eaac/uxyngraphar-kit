"""Fachada: reexporta modules.catalogo.application.catalogo (API estable)."""
import path_motor
from modules.catalogo.application import catalogo as _mod
path_motor.enlazar(__name__, _mod)
