"""Canonical English flat-API for `repair`."""
import path_motor  # noqa: F401
from modules.device.application import repair as _mod
path_motor.enlazar(__name__, _mod)
