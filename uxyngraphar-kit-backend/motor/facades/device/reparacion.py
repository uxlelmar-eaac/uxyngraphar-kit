"""Fachada: reexporta modules.device.application.repair (API estable)."""
import path_motor
from modules.device.application import repair as _mod
path_motor.enlazar(__name__, _mod)
