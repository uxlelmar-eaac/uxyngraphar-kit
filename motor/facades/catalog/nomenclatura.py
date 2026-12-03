"""Fachada: reexporta modules.catalog.application.nomenclatura (API estable)."""
import path_motor
from modules.catalog.application import nomenclatura as _mod
path_motor.enlazar(__name__, _mod)
