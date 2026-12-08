"""Canonical English flat-API for `inbox`."""
import path_motor  # noqa: F401
from modules.process.application import inbox as _mod
path_motor.enlazar(__name__, _mod)
