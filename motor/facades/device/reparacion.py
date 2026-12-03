"""Fachada: reexporta modules.device.application.reparacion (API estable)."""
import path_motor
from modules.device.application import reparacion as _mod
path_motor.enlazar(__name__, _mod)
