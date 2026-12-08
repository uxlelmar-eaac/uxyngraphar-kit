"""Canonical English flat-API for `sources`."""
import path_motor  # noqa: F401
from modules.device.application import sources as _mod
path_motor.enlazar(__name__, _mod)
