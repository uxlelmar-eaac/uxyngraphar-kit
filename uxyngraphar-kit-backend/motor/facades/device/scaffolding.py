"""Facade: re-exports modules.device.application.scaffolding."""
import path_motor
from modules.device.application import scaffolding as _mod

path_motor.bridge(__name__, _mod)
