"""Fachada: reexporta modules.device.application.ia_local (API estable)."""
import path_motor
from modules.device.application import ia_local as _mod
path_motor.enlazar(__name__, _mod)
