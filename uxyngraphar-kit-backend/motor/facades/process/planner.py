"""Facade: re-exports modules.process.application.planner."""
import path_motor
from modules.process.application import planner as _mod

path_motor.bridge(__name__, _mod)
