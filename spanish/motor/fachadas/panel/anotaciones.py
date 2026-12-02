"""Fachada: reexporta modules.panel.application.anotaciones (API estable)."""
import path_motor
from modules.panel.application import anotaciones as _mod
path_motor.enlazar(__name__, _mod)
