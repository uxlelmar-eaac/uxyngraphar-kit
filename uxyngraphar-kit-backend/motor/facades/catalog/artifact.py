"""Facade: re-exports modules.catalog.application.artifact."""
import path_motor
from modules.catalog.application import artifact as _mod

path_motor.bridge(__name__, _mod)
