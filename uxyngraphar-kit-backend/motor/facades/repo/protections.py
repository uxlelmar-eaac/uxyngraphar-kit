"""Facade: re-exports modules.repo.application.protections."""
import path_motor
from modules.repo.application import protections as _mod

path_motor.bridge(__name__, _mod)
