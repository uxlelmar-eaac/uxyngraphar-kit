"""Canonical English flat-API for `pieces`."""
import path_motor  # noqa: F401
from modules.catalog.application import pieces as _mod
path_motor.enlazar(__name__, _mod)
