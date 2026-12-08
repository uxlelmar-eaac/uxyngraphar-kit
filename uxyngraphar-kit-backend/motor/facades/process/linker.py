"""Facade: re-exports modules.process.application.linker."""
import path_motor
from modules.process.application import linker as _mod

path_motor.bridge(__name__, _mod)
