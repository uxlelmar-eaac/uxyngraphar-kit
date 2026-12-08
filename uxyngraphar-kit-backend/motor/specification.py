"""Canonical English flat-API for `specification`."""
import path_motor  # noqa: F401
from modules.catalog.application import specification as _mod
path_motor.enlazar(__name__, _mod)
