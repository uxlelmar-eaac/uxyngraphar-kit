"""Canonical English flat-API for `local_ai`."""
import path_motor  # noqa: F401
from modules.device.application import local_ai as _mod
path_motor.enlazar(__name__, _mod)
