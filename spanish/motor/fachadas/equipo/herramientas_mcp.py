"""Fachada: reexporta modules.equipo.application.herramientas_mcp (API estable)."""
import path_motor
from modules.equipo.application import herramientas_mcp as _mod
path_motor.enlazar(__name__, _mod)
