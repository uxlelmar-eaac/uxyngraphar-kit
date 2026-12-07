"""Fachada: reexporta modules.device.application.kit_home (API estable)."""
import path_motor
from modules.device.application import kit_home as _mod
path_motor.enlazar(__name__, _mod)
