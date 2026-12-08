"""Canonical English flat-API for `protections`."""
import path_motor  # noqa: F401
from modules.repo.application import protections as _mod
path_motor.enlazar(__name__, _mod)
