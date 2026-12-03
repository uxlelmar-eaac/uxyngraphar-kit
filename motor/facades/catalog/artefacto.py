"""Fachada: reexporta modules.catalog.application.artefacto (API estable)."""
import path_motor
from modules.catalog.application import artefacto as _mod
path_motor.enlazar(__name__, _mod)
