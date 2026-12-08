"""Canonical English flat-API for `importer`."""
import path_motor  # noqa: F401
from modules.catalog.application import importer as _mod
path_motor.enlazar(__name__, _mod)
