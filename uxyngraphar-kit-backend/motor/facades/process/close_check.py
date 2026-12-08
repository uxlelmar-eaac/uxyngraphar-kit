"""Facade: re-exports modules.process.application.close_check."""
import path_motor
from modules.process.application import close_check as _mod

path_motor.bridge(__name__, _mod)
