"""Fachada: reexporta modules.catalogo.application.artefacto (API estable)."""
import path_motor
from modules.catalogo.application import artefacto as _mod
path_motor.enlazar(__name__, _mod)
