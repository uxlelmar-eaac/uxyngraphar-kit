"""Fachada: reexporta modules.device.application.projects (API estable)."""
import path_motor
from modules.device.application import projects as _mod
path_motor.enlazar(__name__, _mod)
