"""Canonical English flat-API for `annotations`."""
import path_motor  # noqa: F401
from modules.panel.application import annotations as _mod
path_motor.enlazar(__name__, _mod)
