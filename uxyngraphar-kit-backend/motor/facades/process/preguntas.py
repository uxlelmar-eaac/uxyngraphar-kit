"""Facade: re-exports modules.process.application.clarify."""
import path_motor
from modules.process.application import clarify as _mod

path_motor.enlazar(__name__, _mod)
