"""Fachada: reexporta modules.device.application.github_backup (API estable)."""
import path_motor
from modules.device.application import github_backup as _mod
path_motor.enlazar(__name__, _mod)
