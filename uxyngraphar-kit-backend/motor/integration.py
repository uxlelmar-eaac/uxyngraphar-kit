"""Canonical English flat-API for `integration`."""
import path_motor  # noqa: F401
from modules.repo.application import integration as _mod
path_motor.enlazar(__name__, _mod)
