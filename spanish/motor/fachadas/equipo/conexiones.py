"""Fachada: reexporta modules.equipo.application.conexiones (API estable)."""
import path_motor
from modules.equipo.application import conexiones as _mod
path_motor.enlazar(__name__, _mod)
