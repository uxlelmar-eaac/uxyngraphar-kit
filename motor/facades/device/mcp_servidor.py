"""Fachada: reexporta modules.device.application.mcp_servidor (API estable)."""
import path_motor
from modules.device.application import mcp_servidor as _mod
path_motor.enlazar(__name__, _mod)
