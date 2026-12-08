"""Canonical English flat-API for `saved_flows`."""
import path_motor  # noqa: F401
from modules.device.application import saved_flows as _mod
path_motor.enlazar(__name__, _mod)
