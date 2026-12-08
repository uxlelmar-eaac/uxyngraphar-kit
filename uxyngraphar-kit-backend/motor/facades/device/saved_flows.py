"""Facade: re-exports modules.device.application.saved_flows."""
import path_motor
from modules.device.application import saved_flows as _mod

path_motor.bridge(__name__, _mod)
