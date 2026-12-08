"""Canonical English flat-API for `kit_home`."""
import path_motor  # noqa: F401
from modules.device.application import kit_home as _mod
path_motor.enlazar(__name__, _mod)
