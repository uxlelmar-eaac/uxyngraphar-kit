"""Fachada: reexporta modules.device.application.diagnostico (API estable)."""
import path_motor
from modules.device.application import diagnostico as _mod
path_motor.enlazar(__name__, _mod)
