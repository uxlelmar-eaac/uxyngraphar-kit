"""Fachada: reexporta modules.device.application.processes (API estable)."""
import path_motor
from modules.device.application import processes as _mod
path_motor.enlazar(__name__, _mod)
