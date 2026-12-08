"""Facade: re-exports modules.process.application.instructions."""
import path_motor
from modules.process.application import instructions as _mod

path_motor.bridge(__name__, _mod)
