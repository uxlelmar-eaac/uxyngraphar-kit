"""Fachada: reexporta modules.distribucion.application.arranque_descarga."""
from modules.distribucion.application.arranque_descarga import *  # noqa: F403
from modules.distribucion.application import arranque_descarga as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
