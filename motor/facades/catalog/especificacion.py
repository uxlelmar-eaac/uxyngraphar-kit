"""Fachada: reexporta modules.catalog.application.specification (API estable)."""
import path_motor
from modules.catalog.application import specification as _mod
path_motor.enlazar(__name__, _mod)
