"""Fachada: reexporta modules.device.application.uninstall (API estable)."""
import path_motor
from modules.device.application import uninstall as _mod
path_motor.enlazar(__name__, _mod)
