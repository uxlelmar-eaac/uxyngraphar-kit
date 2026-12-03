"""Canonical English flat-API facade for `mcp_servidor`."""
import path_motor as _pm
import mcp_servidor as _target
_pm.enlazar(__name__, _target)
