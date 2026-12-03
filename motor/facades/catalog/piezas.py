"""Fachada: reexporta modules.catalog.application.piezas (API estable)."""
import path_motor
from modules.catalog.application import piezas as _mod
path_motor.enlazar(__name__, _mod)
