"""Facade: re-exports modules.process.application.inbox."""
import path_motor
from modules.process.application import inbox as _mod

path_motor.enlazar(__name__, _mod)
