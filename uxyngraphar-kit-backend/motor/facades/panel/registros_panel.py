"""Fachada: reexporta modules.panel.application.panel_logs (API estable)."""
import path_motor
from modules.panel.application import panel_logs as _mod
path_motor.enlazar(__name__, _mod)
