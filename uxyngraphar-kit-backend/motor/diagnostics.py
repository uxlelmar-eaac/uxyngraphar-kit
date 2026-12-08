"""Canonical English flat-API for `diagnostics`."""
import path_motor  # noqa: F401
from modules.device.application import diagnostics as _mod
path_motor.enlazar(__name__, _mod)
