"""Fachada: reexporta modules.catalogo.application.generador (API estable)."""
import path_motor
from modules.catalogo.application import generador as _mod
path_motor.enlazar(__name__, _mod)
