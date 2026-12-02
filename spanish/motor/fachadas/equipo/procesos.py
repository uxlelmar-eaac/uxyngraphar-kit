"""Fachada: reexporta modules.equipo.application.procesos (API estable)."""
import path_motor
from modules.equipo.application import procesos as _mod
path_motor.enlazar(__name__, _mod)
