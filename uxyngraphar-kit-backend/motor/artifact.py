"""Canonical English flat-API for `artifact`."""
import path_motor  # noqa: F401
from modules.catalog.application import artifact as _mod
path_motor.enlazar(__name__, _mod)
