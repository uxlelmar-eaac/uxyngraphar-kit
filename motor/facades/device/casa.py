"""Fachada: reexporta modules.device.application.casa (API estable)."""
import path_motor
from modules.device.application import casa as _mod
path_motor.enlazar(__name__, _mod)
