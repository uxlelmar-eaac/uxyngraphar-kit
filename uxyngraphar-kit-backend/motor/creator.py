"""Canonical English flat-API for `creator`."""
import path_motor  # noqa: F401
from modules.catalog.application import creator as _mod
path_motor.enlazar(__name__, _mod)
