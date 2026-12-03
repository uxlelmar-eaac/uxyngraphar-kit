"""Fachada: reexporta modules.device.application.flujos_guardados (API estable)."""
import path_motor
from modules.device.application import flujos_guardados as _mod
path_motor.enlazar(__name__, _mod)
