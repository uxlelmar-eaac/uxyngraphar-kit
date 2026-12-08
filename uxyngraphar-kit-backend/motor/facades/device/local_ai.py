"""Facade: re-exports modules.device.application.local_ai."""
import path_motor
from modules.device.application import local_ai as _mod

path_motor.bridge(__name__, _mod)
