"""Canonical English flat-API for `mcp_server`."""
import path_motor  # noqa: F401
from modules.device.application import mcp_server as _mod
path_motor.enlazar(__name__, _mod)
