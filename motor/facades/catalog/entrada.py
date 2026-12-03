"""Fachada: reexporta modules.catalog.application.entry (API estable)."""
import path_motor
from modules.catalog.application import entry as _mod
path_motor.enlazar(__name__, _mod)
