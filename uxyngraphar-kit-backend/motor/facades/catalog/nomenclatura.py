"""Fachada: reexporta modules.catalog.application.naming (API estable)."""
import path_motor
from modules.catalog.application import naming as _mod
path_motor.enlazar(__name__, _mod)
