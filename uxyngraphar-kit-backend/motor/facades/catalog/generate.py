"""Facade: re-exports modules.catalog.application.generate."""
import path_motor
from modules.catalog.application import generate as _mod

path_motor.bridge(__name__, _mod)
