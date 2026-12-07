"""Fachada: reexporta modules.device.application.reports (API estable)."""
import path_motor
from modules.device.application import reports as _mod
path_motor.enlazar(__name__, _mod)
