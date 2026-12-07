"""Fachada: reexporta modules.catalog.application.publishing (API estable)."""
import path_motor
from modules.catalog.application import publishing as _mod
path_motor.enlazar(__name__, _mod)
