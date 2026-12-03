"""Fachada: reexporta modules.device.application.procesos (API estable)."""
import path_motor
from modules.device.application import procesos as _mod
path_motor.enlazar(__name__, _mod)
