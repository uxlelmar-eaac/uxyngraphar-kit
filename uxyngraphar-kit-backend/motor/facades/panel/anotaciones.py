"""Fachada: reexporta modules.panel.application.annotations (API estable)."""
import path_motor
from modules.panel.application import annotations as _mod
path_motor.enlazar(__name__, _mod)
