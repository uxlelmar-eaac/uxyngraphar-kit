"""Canonical English flat-API for `implemented`."""
import path_motor  # noqa: F401
from modules.catalog.application import implemented as _mod
path_motor.enlazar(__name__, _mod)
