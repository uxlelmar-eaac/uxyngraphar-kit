"""Fachada: reexporta modules.device.application.proyectos (API estable)."""
import path_motor
from modules.device.application import proyectos as _mod
path_motor.enlazar(__name__, _mod)
