"""Canonical English flat-API for `remove_project`."""
import path_motor  # noqa: F401
from modules.device.application import remove_project as _mod
path_motor.enlazar(__name__, _mod)
