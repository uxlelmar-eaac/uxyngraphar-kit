"""Fachada: reexporta modules.equipo.application.grupos (API estable)."""
import path_motor
from modules.equipo.application import grupos as _mod
path_motor.enlazar(__name__, _mod)
