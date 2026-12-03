"""Fachada: reexporta modules.catalog.application.mis_sistemas (API estable)."""
import path_motor
from modules.catalog.application import mis_sistemas as _mod
path_motor.enlazar(__name__, _mod)
