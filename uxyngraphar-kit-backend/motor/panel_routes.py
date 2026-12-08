"""Canonical English flat-API for `panel_routes`."""
import path_motor  # noqa: F401
from modules.panel.application import panel_routes as _mod
path_motor.enlazar(__name__, _mod)
