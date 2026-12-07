"""Canonical English flat-API facade for `auditoria`."""
import path_motor as _pm
import auditoria as _target
_pm.enlazar(__name__, _target)
