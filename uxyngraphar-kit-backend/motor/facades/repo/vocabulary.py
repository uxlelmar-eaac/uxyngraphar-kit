"""Facade: re-exports modules.repo.application.vocabulary."""
import path_motor
from modules.repo.application import vocabulary as _mod

path_motor.bridge(__name__, _mod)
