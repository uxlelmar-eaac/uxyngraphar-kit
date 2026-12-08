"""Facade: re-exports modules.device.application.reports."""
import path_motor
from modules.device.application import reports as _mod

path_motor.bridge(__name__, _mod)
