"""Canonical English flat-API for `generator`."""
import path_motor  # noqa: F401
from modules.catalog.application import generator as _mod
path_motor.enlazar(__name__, _mod)
