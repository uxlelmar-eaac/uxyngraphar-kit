"""Fachada: reexporta modules.device.application.saved_flows (API estable)."""
import path_motor
from modules.device.application import saved_flows as _mod
path_motor.enlazar(__name__, _mod)
