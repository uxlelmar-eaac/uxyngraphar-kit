"""Facade: re-exports modules.panel.application.panel_routes."""
import path_motor
from modules.panel.application import panel_routes as _mod

path_motor.bridge(__name__, _mod)
