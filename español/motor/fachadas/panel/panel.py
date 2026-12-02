"""Fachada: reexporta modules.panel.application.panel (API estable)."""
from modules.panel.application.panel import *  # noqa: F403
from modules.panel.application import panel as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
