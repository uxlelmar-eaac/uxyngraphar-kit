"""Fachada: reexporta modules.catalog.application.importer (API estable)."""
import path_motor
from modules.catalog.application import importer as _mod
path_motor.enlazar(__name__, _mod)
