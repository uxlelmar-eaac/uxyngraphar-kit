"""Fachada: reexporta modules.catalog.application.generar (API estable)."""
import path_motor
from modules.catalog.application import generar as _mod
path_motor.enlazar(__name__, _mod)
