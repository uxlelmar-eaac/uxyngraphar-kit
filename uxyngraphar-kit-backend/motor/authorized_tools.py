"""Canonical English flat-API for `authorized_tools`."""
import path_motor  # noqa: F401
from modules.process.application import authorized_tools as _mod
path_motor.enlazar(__name__, _mod)
