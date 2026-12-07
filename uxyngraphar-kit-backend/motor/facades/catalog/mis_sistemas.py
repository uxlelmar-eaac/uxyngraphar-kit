"""Fachada: reexporta modules.catalog.application.my_systems (API estable)."""
import path_motor
from modules.catalog.application import my_systems as _mod
path_motor.enlazar(__name__, _mod)
