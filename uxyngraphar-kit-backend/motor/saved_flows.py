"""Canonical English flat-API facade for `flujos_guardados`."""
import path_motor as _pm
import flujos_guardados as _target
_pm.enlazar(__name__, _target)
