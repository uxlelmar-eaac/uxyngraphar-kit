"""Facade: re-exports modules.panel.application.annotations."""
import path_motor
from modules.panel.application import annotations as _mod

path_motor.bridge(__name__, _mod)
