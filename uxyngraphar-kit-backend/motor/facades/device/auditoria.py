"""Fachada: reexporta modules.device.application.audit (API estable)."""
import path_motor
from modules.device.application import audit as _mod
path_motor.enlazar(__name__, _mod)
