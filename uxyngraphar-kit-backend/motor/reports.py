"""Canonical English flat-API for `reports`."""
import path_motor  # noqa: F401
from modules.device.application import reports as _mod
path_motor.enlazar(__name__, _mod)
