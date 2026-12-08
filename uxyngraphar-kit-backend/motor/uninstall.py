"""Canonical English flat-API for `uninstall`."""
import path_motor  # noqa: F401
from modules.device.application import uninstall as _mod
path_motor.enlazar(__name__, _mod)
