"""Fachada: reexporta modules.equipo.application.reparacion (API estable)."""
import path_motor
from modules.equipo.application import reparacion as _mod
path_motor.enlazar(__name__, _mod)
