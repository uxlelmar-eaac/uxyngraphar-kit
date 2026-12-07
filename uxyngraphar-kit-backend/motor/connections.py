"""Canonical English flat-API facade for `conexiones`."""
import path_motor as _pm
import conexiones as _target
_pm.enlazar(__name__, _target)
