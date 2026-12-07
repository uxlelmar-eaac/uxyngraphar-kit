"""Fachada: reexporta modules.device.application.local_ai (API estable)."""
import path_motor
from modules.device.application import local_ai as _mod
path_motor.enlazar(__name__, _mod)
