"""Canonical English flat-API for `close_check`."""
import path_motor  # noqa: F401
from modules.process.application import close_check as _mod
path_motor.enlazar(__name__, _mod)
