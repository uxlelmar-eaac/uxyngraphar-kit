"""Fachada: reexporta modules.device.application.conexiones (API estable)."""
import path_motor
from modules.device.application import conexiones as _mod
path_motor.enlazar(__name__, _mod)
