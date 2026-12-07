"""Fachada: reexporta modules.panel.application.panel (API estable)."""
import path_motor
from modules.panel.application import panel as _mod
path_motor.enlazar(__name__, _mod)
