"""Fachada: reexporta modules.cli.application.cli (API estable)."""
import path_motor
from modules.cli.application import cli as _mod
path_motor.enlazar(__name__, _mod)
