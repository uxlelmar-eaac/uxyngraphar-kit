"""Fachada: reexporta modules.equipo.application.proyectos (API estable)."""
import path_motor
from modules.equipo.application import proyectos as _mod
path_motor.enlazar(__name__, _mod)
