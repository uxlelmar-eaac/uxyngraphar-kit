"""Fachada: reexporta modules.device.application.diagnostics (API estable)."""
import path_motor
from modules.device.application import diagnostics as _mod
path_motor.enlazar(__name__, _mod)
