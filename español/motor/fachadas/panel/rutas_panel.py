"""Fachada: reexporta modules.panel.application.rutas_panel (API estable)."""
import path_motor
from modules.panel.application import rutas_panel as _mod
path_motor.enlazar(__name__, _mod)
