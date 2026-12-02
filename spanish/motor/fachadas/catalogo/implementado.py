"""Fachada: reexporta modules.catalogo.application.implementado (API estable)."""
import path_motor
from modules.catalogo.application import implementado as _mod
path_motor.enlazar(__name__, _mod)
