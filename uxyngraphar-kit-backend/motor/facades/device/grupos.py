"""Fachada: reexporta modules.device.application.groups (API estable)."""
import path_motor
from modules.device.application import groups as _mod
path_motor.enlazar(__name__, _mod)
