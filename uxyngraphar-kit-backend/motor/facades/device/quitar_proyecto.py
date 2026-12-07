"""Fachada: reexporta modules.device.application.remove_project (API estable)."""
import path_motor
from modules.device.application import remove_project as _mod
path_motor.enlazar(__name__, _mod)
