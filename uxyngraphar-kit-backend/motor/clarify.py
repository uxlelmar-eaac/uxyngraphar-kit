"""Canonical English flat-API for `clarify`."""
import path_motor  # noqa: F401
from modules.process.application import clarify as _mod
path_motor.enlazar(__name__, _mod)
