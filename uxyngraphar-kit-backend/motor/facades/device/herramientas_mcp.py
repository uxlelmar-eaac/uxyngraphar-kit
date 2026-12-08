"""Spanish 1.x alias facade → `mcp_tools`."""
import path_motor
import mcp_tools as _mod

path_motor.enlazar(__name__, _mod)
