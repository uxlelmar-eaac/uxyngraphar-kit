"""Fachada: reexporta modules.equipo.application.reportes (API estable)."""
import path_motor
from modules.equipo.application import reportes as _mod
path_motor.enlazar(__name__, _mod)
