"""Fachada: reexporta modules.panel.application.registros_panel (API estable)."""
import path_motor
from modules.panel.application import registros_panel as _mod
path_motor.enlazar(__name__, _mod)
