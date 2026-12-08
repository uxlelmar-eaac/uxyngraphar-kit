"""Canonical English flat-API for `catalog`."""
import path_motor  # noqa: F401
from modules.catalog.application import catalog as _mod
path_motor.enlazar(__name__, _mod)
