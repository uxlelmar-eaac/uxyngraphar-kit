"""Facade: re-exports modules.device.application.diagnostics."""
import path_motor
from modules.device.application import diagnostics as _mod

path_motor.bridge(__name__, _mod)
