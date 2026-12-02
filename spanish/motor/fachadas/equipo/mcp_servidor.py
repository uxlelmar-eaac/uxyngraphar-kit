"""Fachada: reexporta modules.equipo.application.mcp_servidor (API estable)."""
import path_motor
from modules.equipo.application import mcp_servidor as _mod
path_motor.enlazar(__name__, _mod)
