"""Fachada: reexporta modules.distribucion.application.arranque."""
from modules.distribucion.application.arranque import *  # noqa: F403
from modules.distribucion.application import arranque as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
