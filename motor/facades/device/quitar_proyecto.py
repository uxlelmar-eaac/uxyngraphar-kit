"""Fachada: reexporta modules.device.application.quitar_proyecto (API estable)."""
import path_motor
from modules.device.application import quitar_proyecto as _mod
path_motor.enlazar(__name__, _mod)
