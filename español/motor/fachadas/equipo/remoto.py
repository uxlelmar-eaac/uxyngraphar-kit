"""Fachada: reexporta modules.equipo.application.remoto (API estable)."""
import path_motor
from modules.equipo.application import remoto as _mod
path_motor.enlazar(__name__, _mod)
