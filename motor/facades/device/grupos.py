"""Fachada: reexporta modules.device.application.grupos (API estable)."""
import path_motor
from modules.device.application import grupos as _mod
path_motor.enlazar(__name__, _mod)
