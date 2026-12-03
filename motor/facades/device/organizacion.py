"""Fachada: reexporta modules.device.application.organizacion (API estable)."""
import path_motor
from modules.device.application import organizacion as _mod
path_motor.enlazar(__name__, _mod)
