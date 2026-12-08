"""Canonical English flat-API for `audit`."""
import path_motor  # noqa: F401
from modules.device.application import audit as _mod
path_motor.enlazar(__name__, _mod)
