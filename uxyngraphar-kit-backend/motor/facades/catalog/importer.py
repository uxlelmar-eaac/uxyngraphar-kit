"""Facade: re-exports modules.catalog.application.importer."""
import path_motor
from modules.catalog.application import importer as _mod

path_motor.bridge(__name__, _mod)
