"""Fachada: reexporta modules.catalog.application.importar (API estable)."""
import path_motor
from modules.catalog.application import importar as _mod
path_motor.enlazar(__name__, _mod)
