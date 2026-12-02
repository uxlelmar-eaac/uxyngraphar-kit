"""Fachada: reexporta modules.catalogo.application.publicacion (API estable)."""
import path_motor
from modules.catalogo.application import publicacion as _mod
path_motor.enlazar(__name__, _mod)
