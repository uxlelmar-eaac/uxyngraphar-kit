"""Canonical English flat-API for `entry`."""
import path_motor  # noqa: F401
from modules.catalog.application import entry as _mod
path_motor.enlazar(__name__, _mod)
