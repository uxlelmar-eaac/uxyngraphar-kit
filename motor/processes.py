"""Canonical English flat-API facade for `procesos`."""
import path_motor as _pm
import procesos as _target
_pm.enlazar(__name__, _target)
