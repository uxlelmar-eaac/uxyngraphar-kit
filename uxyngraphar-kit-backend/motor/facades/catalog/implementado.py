"""Fachada: reexporta modules.catalog.application.implemented (API estable)."""
import path_motor
from modules.catalog.application import implemented as _mod
path_motor.enlazar(__name__, _mod)
