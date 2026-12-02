"""API estable de transacciones (import plano con solo motor/ en sys.path)."""
import path_motor  # noqa: F401
from modules.repo.application import transaccion as _mod
path_motor.enlazar(__name__, _mod)
