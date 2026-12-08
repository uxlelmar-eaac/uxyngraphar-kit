"""Facade: re-exports modules.device.application.kit_home."""
import path_motor
from modules.device.application import kit_home as _mod

path_motor.bridge(__name__, _mod)
