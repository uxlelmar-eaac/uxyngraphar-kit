"""Facade: re-exports modules.device.application.mcp_tools."""
import path_motor
from modules.device.application import mcp_tools as _mod

path_motor.bridge(__name__, _mod)
