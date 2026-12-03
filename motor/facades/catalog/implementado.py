"""Fachada: reexporta modules.catalog.application.implementado (API estable)."""
import path_motor
from modules.catalog.application import implementado as _mod
path_motor.enlazar(__name__, _mod)
