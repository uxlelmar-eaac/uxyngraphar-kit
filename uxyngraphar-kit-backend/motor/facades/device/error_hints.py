"""Facade: re-exports modules.device.application.error_hints."""
import path_motor
from modules.device.application import error_hints as _mod

path_motor.bridge(__name__, _mod)
