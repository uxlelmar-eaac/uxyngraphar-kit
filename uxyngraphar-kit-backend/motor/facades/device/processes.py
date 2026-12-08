"""Facade: re-exports modules.device.application.processes."""
import path_motor
from modules.device.application import processes as _mod

path_motor.bridge(__name__, _mod)
