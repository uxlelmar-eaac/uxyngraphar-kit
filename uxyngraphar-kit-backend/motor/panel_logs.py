"""Canonical English flat-API for `panel_logs`."""
import path_motor  # noqa: F401
from modules.panel.application import panel_logs as _mod
path_motor.enlazar(__name__, _mod)
