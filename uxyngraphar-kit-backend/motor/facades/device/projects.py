"""Facade: re-exports modules.device.application.projects."""
import path_motor
from modules.device.application import projects as _mod

path_motor.bridge(__name__, _mod)
