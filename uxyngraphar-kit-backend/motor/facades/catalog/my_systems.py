"""Facade: re-exports modules.catalog.application.my_systems."""
import path_motor
from modules.catalog.application import my_systems as _mod

path_motor.bridge(__name__, _mod)
