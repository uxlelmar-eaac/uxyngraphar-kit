"""Canonical English flat-API for `github_backup`."""
import path_motor  # noqa: F401
from modules.device.application import github_backup as _mod
path_motor.enlazar(__name__, _mod)
