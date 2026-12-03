"""Fachada: reexporta modules.device.application.respaldo_github (API estable)."""
import path_motor
from modules.device.application import respaldo_github as _mod
path_motor.enlazar(__name__, _mod)
