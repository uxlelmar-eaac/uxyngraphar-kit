"""API estable (import plano con solo motor/ en sys.path)."""
import path_motor  # noqa: F401
from modules.catalogo.application import publicacion as _mod
path_motor.enlazar(__name__, _mod)
