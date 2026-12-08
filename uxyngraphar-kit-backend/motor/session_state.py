"""Canonical English flat-API for `session_state`."""
import path_motor  # noqa: F401
from modules.process.application import session_state as _mod
path_motor.enlazar(__name__, _mod)
