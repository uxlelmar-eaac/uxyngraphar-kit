"""Canonical English flat-API for `naming`."""
import path_motor  # noqa: F401
from modules.catalog.application import naming as _mod
path_motor.enlazar(__name__, _mod)
