"""Fachada: reexporta modules.device.application.desinstalacion (API estable)."""
import path_motor
from modules.device.application import desinstalacion as _mod
path_motor.enlazar(__name__, _mod)
