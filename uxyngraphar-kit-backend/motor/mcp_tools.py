"""Canonical English flat-API facade for `herramientas_mcp`."""
import path_motor as _pm
import herramientas_mcp as _target
_pm.enlazar(__name__, _target)
