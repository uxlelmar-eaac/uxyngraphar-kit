"""Fachada: reexporta modules.catalog.application.completion (API estable)."""
import path_motor
from modules.catalog.application import completion as _mod
path_motor.enlazar(__name__, _mod)
