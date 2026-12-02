"""Fachada: reexporta modules.equipo.application.nucleo (API estable)."""
import path_motor
from modules.equipo.application import nucleo as _mod
path_motor.enlazar(__name__, _mod)
