"""Facade: re-exports modules.catalog.application.specification."""
import path_motor
from modules.catalog.application import specification as _mod

path_motor.bridge(__name__, _mod)
