"""Fachada: reexporta modules.device.application.mcp_tools (API estable)."""
import path_motor
from modules.device.application import mcp_tools as _mod
path_motor.enlazar(__name__, _mod)
