"""Canonical English flat-API for `processes`."""
import path_motor  # noqa: F401
from modules.device.application import processes as _mod
path_motor.enlazar(__name__, _mod)
