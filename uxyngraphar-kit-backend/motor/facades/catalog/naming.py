"""Facade: re-exports modules.catalog.application.naming."""
import path_motor
from modules.catalog.application import naming as _mod

path_motor.bridge(__name__, _mod)
