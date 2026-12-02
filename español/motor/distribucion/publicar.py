"""Fachada: reexporta modules.distribucion.application.publicar."""
from modules.distribucion.application.publicar import *  # noqa: F403
from modules.distribucion.application import publicar as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
