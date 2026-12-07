"""Fachada: reexporta modules.catalog.application.catalog (API estable)."""
import path_motor
from modules.catalog.application import catalog as _mod
path_motor.enlazar(__name__, _mod)
