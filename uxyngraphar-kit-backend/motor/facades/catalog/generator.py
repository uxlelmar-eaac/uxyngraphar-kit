"""Facade: re-exports modules.catalog.application.generator."""
import path_motor
from modules.catalog.application import generator as _mod

path_motor.bridge(__name__, _mod)
