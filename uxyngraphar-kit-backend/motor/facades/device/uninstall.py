"""Facade: re-exports modules.device.application.uninstall."""
import path_motor
from modules.device.application import uninstall as _mod

path_motor.bridge(__name__, _mod)
