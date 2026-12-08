"""Spanish 1.x alias facade → `mcp_server`."""
import path_motor
import mcp_server as _mod

path_motor.enlazar(__name__, _mod)
