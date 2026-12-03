"""Fachada: reexporta modules.catalog.application.generador (API estable)."""
import path_motor
from modules.catalog.application import generador as _mod
path_motor.enlazar(__name__, _mod)
