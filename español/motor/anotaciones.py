"""Fachada: reexporta modules.panel.application.anotaciones (API estable)."""
from modules.panel.application.anotaciones import *  # noqa: F403
from modules.panel.application import anotaciones as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
