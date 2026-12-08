"""Facade: re-exports modules.device.application.agent."""
import path_motor
from modules.device.application import agent as _mod

path_motor.bridge(__name__, _mod)
