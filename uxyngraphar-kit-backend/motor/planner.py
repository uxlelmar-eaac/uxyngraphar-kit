"""Canonical English flat-API for `planner`."""
import path_motor  # noqa: F401
from modules.process.application import planner as _mod
path_motor.enlazar(__name__, _mod)
