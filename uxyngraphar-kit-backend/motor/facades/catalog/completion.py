"""Facade: re-exports modules.catalog.application.completion."""
import path_motor
from modules.catalog.application import completion as _mod

path_motor.bridge(__name__, _mod)
