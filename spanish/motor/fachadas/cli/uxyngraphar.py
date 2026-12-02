"""Fachada: reexporta modules.cli.application.uxyngraphar (API estable)."""
import path_motor
from modules.cli.application import uxyngraphar as _mod
path_motor.enlazar(__name__, _mod)
