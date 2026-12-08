"""Spanish 1.x flat-API alias → `mcp_server`."""
import path_motor as _pm
import mcp_server as _target
_pm.enlazar(__name__, _target)
