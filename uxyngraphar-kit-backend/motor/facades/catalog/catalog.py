"""Facade: re-exports modules.catalog.application.catalog."""
import path_motor
from modules.catalog.application import catalog as _mod

path_motor.bridge(__name__, _mod)
