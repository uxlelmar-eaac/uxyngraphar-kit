"""Fachada: reexporta modules.device.application.agent (API estable)."""
import path_motor
from modules.device.application import agent as _mod
path_motor.enlazar(__name__, _mod)
