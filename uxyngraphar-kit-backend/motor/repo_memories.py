"""Canonical English flat-API for `repo_memories`."""
import path_motor  # noqa: F401
from modules.repo.application import repo_memories as _mod
path_motor.enlazar(__name__, _mod)
