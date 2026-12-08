"""Facade: re-exports modules.device.application.groups."""
import path_motor
from modules.device.application import groups as _mod

path_motor.bridge(__name__, _mod)
