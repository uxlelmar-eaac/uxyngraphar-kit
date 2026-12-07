"""Fachada: reexporta modules.repo.application.transaction (API estable)."""
import path_motor
from modules.repo.application import transaction as _mod
path_motor.enlazar(__name__, _mod)
