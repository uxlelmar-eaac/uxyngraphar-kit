"""Fachada: reexporta modules.device.application.sources (API estable)."""
import path_motor
from modules.device.application import sources as _mod
path_motor.enlazar(__name__, _mod)
