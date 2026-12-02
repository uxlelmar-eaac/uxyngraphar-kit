"""Fachada: reexporta modules.equipo.application.quitar_proyecto (API estable)."""
import path_motor
from modules.equipo.application import quitar_proyecto as _mod
path_motor.enlazar(__name__, _mod)
