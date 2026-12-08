"""Facade: re-exports modules.device.application.organization."""
import path_motor
from modules.device.application import organization as _mod

path_motor.bridge(__name__, _mod)
