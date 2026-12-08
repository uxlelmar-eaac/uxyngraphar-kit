"""Canonical English flat-API for `my_systems`."""
import path_motor  # noqa: F401
from modules.catalog.application import my_systems as _mod
path_motor.enlazar(__name__, _mod)
