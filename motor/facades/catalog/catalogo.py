"""Fachada: reexporta modules.catalog.application.catalogo (API estable)."""
import path_motor
from modules.catalog.application import catalogo as _mod
path_motor.enlazar(__name__, _mod)
