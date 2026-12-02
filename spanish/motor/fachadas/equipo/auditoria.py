"""Fachada: reexporta modules.equipo.application.auditoria (API estable)."""
import path_motor
from modules.equipo.application import auditoria as _mod
path_motor.enlazar(__name__, _mod)
