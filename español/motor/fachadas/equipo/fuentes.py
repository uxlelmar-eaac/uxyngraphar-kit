"""Fachada: reexporta modules.equipo.application.fuentes (API estable)."""
import path_motor
from modules.equipo.application import fuentes as _mod
path_motor.enlazar(__name__, _mod)
