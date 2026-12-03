"""Fachada: reexporta modules.catalog.application.artifact (API estable)."""
import path_motor
from modules.catalog.application import artifact as _mod
path_motor.enlazar(__name__, _mod)
