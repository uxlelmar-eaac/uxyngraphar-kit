"""Facade: re-exports modules.catalog.application.creator."""
import path_motor
from modules.catalog.application import creator as _mod

path_motor.bridge(__name__, _mod)
