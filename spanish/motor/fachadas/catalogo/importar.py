"""Fachada: reexporta modules.catalogo.application.importar (API estable)."""
import path_motor
from modules.catalogo.application import importar as _mod
path_motor.enlazar(__name__, _mod)
