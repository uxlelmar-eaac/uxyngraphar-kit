"""Canonical English flat-API for `groups`."""
import path_motor  # noqa: F401
from modules.device.application import groups as _mod
path_motor.enlazar(__name__, _mod)
