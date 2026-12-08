"""Canonical English flat-API for `linker`."""
import path_motor  # noqa: F401
from modules.process.application import linker as _mod
path_motor.enlazar(__name__, _mod)
