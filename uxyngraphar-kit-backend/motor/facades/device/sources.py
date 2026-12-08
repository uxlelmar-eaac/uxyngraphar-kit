"""Facade: re-exports modules.device.application.sources."""
import path_motor
from modules.device.application import sources as _mod

path_motor.bridge(__name__, _mod)
