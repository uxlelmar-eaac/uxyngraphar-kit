"""Facade: re-exports modules.device.application.core."""
import path_motor
from modules.device.application import core as _mod

path_motor.bridge(__name__, _mod)
