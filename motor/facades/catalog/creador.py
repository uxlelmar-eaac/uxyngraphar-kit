"""Fachada: reexporta modules.catalog.application.creator (API estable)."""
import path_motor
from modules.catalog.application import creator as _mod
path_motor.enlazar(__name__, _mod)
