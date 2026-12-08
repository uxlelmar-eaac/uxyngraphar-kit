"""Canonical English flat-API for `connections`."""
import path_motor  # noqa: F401
from modules.device.application import connections as _mod
path_motor.enlazar(__name__, _mod)
