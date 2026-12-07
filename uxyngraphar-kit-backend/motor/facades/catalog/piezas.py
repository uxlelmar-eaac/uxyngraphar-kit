"""Fachada: reexporta modules.catalog.application.pieces (API estable)."""
import path_motor
from modules.catalog.application import pieces as _mod
path_motor.enlazar(__name__, _mod)
