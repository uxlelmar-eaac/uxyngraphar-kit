"""Facade: re-exports modules.device.application.connections."""
import path_motor
from modules.device.application import connections as _mod

path_motor.bridge(__name__, _mod)
