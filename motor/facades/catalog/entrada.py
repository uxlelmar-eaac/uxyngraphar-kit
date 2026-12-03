"""Fachada: reexporta modules.catalog.application.entrada (API estable)."""
import path_motor
from modules.catalog.application import entrada as _mod
path_motor.enlazar(__name__, _mod)
