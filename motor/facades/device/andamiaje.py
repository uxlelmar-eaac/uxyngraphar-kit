"""Fachada: reexporta modules.device.application.andamiaje (API estable)."""
import path_motor
from modules.device.application import andamiaje as _mod
path_motor.enlazar(__name__, _mod)
