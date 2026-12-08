"""Facade: re-exports modules.device.application.remote."""
import path_motor
from modules.device.application import remote as _mod

path_motor.bridge(__name__, _mod)
