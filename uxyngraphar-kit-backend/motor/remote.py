"""Canonical English flat-API for `remote`."""
import path_motor  # noqa: F401
from modules.device.application import remote as _mod
path_motor.enlazar(__name__, _mod)
