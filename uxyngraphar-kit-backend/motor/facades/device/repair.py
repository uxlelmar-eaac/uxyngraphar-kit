"""Facade: re-exports modules.device.application.repair."""
import path_motor
from modules.device.application import repair as _mod

path_motor.bridge(__name__, _mod)
