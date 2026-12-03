"""Fachada: reexporta modules.catalog.application.creador (API estable)."""
import path_motor
from modules.catalog.application import creador as _mod
path_motor.enlazar(__name__, _mod)
