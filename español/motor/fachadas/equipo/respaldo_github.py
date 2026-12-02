"""Fachada: reexporta modules.equipo.application.respaldo_github (API estable)."""
import path_motor
from modules.equipo.application import respaldo_github as _mod
path_motor.enlazar(__name__, _mod)
