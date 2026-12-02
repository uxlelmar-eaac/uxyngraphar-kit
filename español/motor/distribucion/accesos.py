"""Fachada: reexporta modules.distribucion.application.accesos."""
from modules.distribucion.application.accesos import *  # noqa: F403
from modules.distribucion.application import accesos as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
