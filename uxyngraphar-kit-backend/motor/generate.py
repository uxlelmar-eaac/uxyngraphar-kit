"""Canonical English flat-API for `generate`."""
import path_motor  # noqa: F401
from modules.catalog.application import generate as _mod
path_motor.enlazar(__name__, _mod)
