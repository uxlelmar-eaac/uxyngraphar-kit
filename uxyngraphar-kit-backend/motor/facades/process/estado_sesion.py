"""Facade: re-exports modules.process.application.session_state."""
import path_motor
from modules.process.application import session_state as _mod

path_motor.enlazar(__name__, _mod)
