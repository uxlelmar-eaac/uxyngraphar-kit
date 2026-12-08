"""Facade: re-exports modules.device.application.tool."""
import path_motor
from modules.device.application import tool as _mod

path_motor.bridge(__name__, _mod)
