"""Canonical English flat-API for `vocabulary`."""
import path_motor  # noqa: F401
from modules.repo.application import vocabulary as _mod
path_motor.enlazar(__name__, _mod)
