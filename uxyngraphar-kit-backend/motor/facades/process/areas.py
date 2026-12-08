"""Facade: re-exports modules.process.application.areas."""
import path_motor
from modules.process.application import areas as _mod

path_motor.enlazar(__name__, _mod)
