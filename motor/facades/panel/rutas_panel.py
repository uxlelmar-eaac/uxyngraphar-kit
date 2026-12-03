"""Fachada: reexporta modules.panel.application.panel_routes (API estable)."""
import path_motor
from modules.panel.application import panel_routes as _mod
path_motor.enlazar(__name__, _mod)
