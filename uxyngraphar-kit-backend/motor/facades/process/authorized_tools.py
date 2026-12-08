"""Facade: re-exports modules.process.application.authorized_tools."""
import path_motor
from modules.process.application import authorized_tools as _mod

path_motor.bridge(__name__, _mod)
