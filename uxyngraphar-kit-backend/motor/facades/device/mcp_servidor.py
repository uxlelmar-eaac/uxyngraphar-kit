"""Fachada: reexporta modules.device.application.mcp_server (API estable)."""
import path_motor
from modules.device.application import mcp_server as _mod
path_motor.enlazar(__name__, _mod)
