"""Fachada: reexporta modules.catalogo.application.mis_sistemas (API estable)."""
import path_motor
from modules.catalogo.application import mis_sistemas as _mod
path_motor.enlazar(__name__, _mod)
