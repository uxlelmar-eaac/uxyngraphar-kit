"""Fachada: reexporta modules.catalog.application.generator (API estable)."""
import path_motor
from modules.catalog.application import generator as _mod
path_motor.enlazar(__name__, _mod)
