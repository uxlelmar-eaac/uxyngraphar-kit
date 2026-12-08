"""Facade: re-exports modules.catalog.application.implemented."""
import path_motor
from modules.catalog.application import implemented as _mod

path_motor.bridge(__name__, _mod)
