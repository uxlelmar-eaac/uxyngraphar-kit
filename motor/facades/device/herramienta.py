"""Fachada: reexporta modules.device.application.herramienta (API estable)."""
import path_motor
from modules.device.application import herramienta as _mod
path_motor.enlazar(__name__, _mod)
