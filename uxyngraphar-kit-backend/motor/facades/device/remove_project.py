"""Facade: re-exports modules.device.application.remove_project."""
import path_motor
from modules.device.application import remove_project as _mod

path_motor.bridge(__name__, _mod)
