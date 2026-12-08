"""Facade: re-exports modules.device.application.mcp_server."""
import path_motor
from modules.device.application import mcp_server as _mod

path_motor.bridge(__name__, _mod)
