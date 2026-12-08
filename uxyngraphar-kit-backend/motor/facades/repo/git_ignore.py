"""Facade: re-exports modules.repo.application.git_ignore."""
import path_motor
from modules.repo.application import git_ignore as _mod

path_motor.bridge(__name__, _mod)
