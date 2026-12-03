"""Fachada: reexporta modules.catalog.application.generate (API estable)."""
import path_motor
from modules.catalog.application import generate as _mod
path_motor.enlazar(__name__, _mod)
