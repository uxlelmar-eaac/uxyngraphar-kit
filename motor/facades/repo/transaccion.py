"""Fachada: reexporta modules.repo.application.transaccion (API estable)."""
import path_motor
from modules.repo.application import transaccion as _mod
path_motor.enlazar(__name__, _mod)
