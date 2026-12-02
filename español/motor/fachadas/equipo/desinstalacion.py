"""Fachada: reexporta modules.equipo.application.desinstalacion (API estable)."""
import path_motor
from modules.equipo.application import desinstalacion as _mod
path_motor.enlazar(__name__, _mod)
