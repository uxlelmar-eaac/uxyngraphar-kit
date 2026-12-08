"""Canonical English flat-API for `instructions`."""
import path_motor  # noqa: F401
from modules.process.application import instructions as _mod
path_motor.enlazar(__name__, _mod)
