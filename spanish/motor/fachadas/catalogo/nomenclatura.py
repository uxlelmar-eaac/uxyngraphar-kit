"""Fachada: reexporta modules.catalogo.application.nomenclatura (API estable)."""
import path_motor
from modules.catalogo.application import nomenclatura as _mod
path_motor.enlazar(__name__, _mod)
