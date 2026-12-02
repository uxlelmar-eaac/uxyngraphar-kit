"""Fachada: reexporta modules.equipo.application.organizacion (API estable)."""
import path_motor
from modules.equipo.application import organizacion as _mod
path_motor.enlazar(__name__, _mod)
