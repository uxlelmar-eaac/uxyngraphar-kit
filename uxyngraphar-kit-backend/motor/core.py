"""Canonical English flat-API for `core`."""
import path_motor  # noqa: F401
from modules.device.application import core as _mod
path_motor.enlazar(__name__, _mod)
