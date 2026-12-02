"""Fachada: reexporta modules.equipo.application.diagnostico (API estable)."""
import path_motor
from modules.equipo.application import diagnostico as _mod
path_motor.enlazar(__name__, _mod)
