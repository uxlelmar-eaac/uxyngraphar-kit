"""Fachada: reexporta modules.equipo.application.herramienta (API estable)."""
import path_motor
from modules.equipo.application import herramienta as _mod
path_motor.enlazar(__name__, _mod)
