"""Facade: re-exports modules.catalog.application.publishing."""
import path_motor
from modules.catalog.application import publishing as _mod

path_motor.bridge(__name__, _mod)
