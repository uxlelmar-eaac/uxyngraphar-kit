"""Fachada: reexporta modules.device.application.organization (API estable)."""
import path_motor
from modules.device.application import organization as _mod
path_motor.enlazar(__name__, _mod)
