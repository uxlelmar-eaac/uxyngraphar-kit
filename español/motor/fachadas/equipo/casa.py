"""Fachada: reexporta modules.equipo.application.casa (API estable)."""
import path_motor
from modules.equipo.application import casa as _mod
path_motor.enlazar(__name__, _mod)
