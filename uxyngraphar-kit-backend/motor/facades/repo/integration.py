"""Facade: re-exports modules.repo.application.integration."""
import path_motor
from modules.repo.application import integration as _mod

path_motor.bridge(__name__, _mod)
