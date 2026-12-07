"""Fachada: reexporta modules.device.application.scaffolding (API estable)."""
import path_motor
from modules.device.application import scaffolding as _mod
path_motor.enlazar(__name__, _mod)
