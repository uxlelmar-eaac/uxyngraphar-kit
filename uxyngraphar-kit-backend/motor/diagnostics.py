"""Canonical English flat-API facade for `diagnostico`."""
import path_motor as _pm
import diagnostico as _target
_pm.enlazar(__name__, _target)
