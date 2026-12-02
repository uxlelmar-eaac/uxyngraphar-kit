"""Fachada: reexporta modules.equipo.application.andamiaje (API estable)."""
import path_motor
from modules.equipo.application import andamiaje as _mod
path_motor.enlazar(__name__, _mod)
