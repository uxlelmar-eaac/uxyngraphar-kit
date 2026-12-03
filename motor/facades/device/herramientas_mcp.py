"""Fachada: reexporta modules.device.application.herramientas_mcp (API estable)."""
import path_motor
from modules.device.application import herramientas_mcp as _mod
path_motor.enlazar(__name__, _mod)
