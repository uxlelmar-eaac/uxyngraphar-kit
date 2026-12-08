"""Facade: re-exports modules.catalog.application.pieces."""
import path_motor
from modules.catalog.application import pieces as _mod

path_motor.bridge(__name__, _mod)
