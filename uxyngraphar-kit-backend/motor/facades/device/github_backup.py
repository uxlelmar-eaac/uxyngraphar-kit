"""Facade: re-exports modules.device.application.github_backup."""
import path_motor
from modules.device.application import github_backup as _mod

path_motor.bridge(__name__, _mod)
