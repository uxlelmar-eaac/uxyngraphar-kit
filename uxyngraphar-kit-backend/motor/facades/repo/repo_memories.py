"""Facade: re-exports modules.repo.application.repo_memories."""
import path_motor
from modules.repo.application import repo_memories as _mod

path_motor.bridge(__name__, _mod)
