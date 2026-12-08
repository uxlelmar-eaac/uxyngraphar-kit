"""Canonical English flat-API for `agent`."""
import path_motor  # noqa: F401
from modules.device.application import agent as _mod
path_motor.enlazar(__name__, _mod)
