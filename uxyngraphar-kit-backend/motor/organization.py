"""Canonical English flat-API for `organization`."""
import path_motor  # noqa: F401
from modules.device.application import organization as _mod
path_motor.enlazar(__name__, _mod)
