"""Canonical English flat-API for `completion`."""
import path_motor  # noqa: F401
from modules.catalog.application import completion as _mod
path_motor.enlazar(__name__, _mod)
