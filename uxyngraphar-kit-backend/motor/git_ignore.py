"""Canonical English flat-API for `git_ignore`."""
import path_motor  # noqa: F401
from modules.repo.application import git_ignore as _mod
path_motor.enlazar(__name__, _mod)
