"""Fachada: reexporta modules.catalog.application.publicacion (API estable)."""
import path_motor
from modules.catalog.application import publicacion as _mod
path_motor.enlazar(__name__, _mod)
