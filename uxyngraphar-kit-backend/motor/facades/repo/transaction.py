"""Facade: re-exports modules.repo.application.transaction."""
import path_motor
from modules.repo.application import transaction as _mod

path_motor.bridge(__name__, _mod)
