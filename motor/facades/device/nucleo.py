"""Fachada: reexporta modules.device.application.nucleo (API estable)."""
import path_motor
from modules.device.application import nucleo as _mod
path_motor.enlazar(__name__, _mod)
