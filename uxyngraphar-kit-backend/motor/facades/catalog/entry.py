"""Facade: re-exports modules.catalog.application.entry."""
import path_motor
from modules.catalog.application import entry as _mod

path_motor.bridge(__name__, _mod)
