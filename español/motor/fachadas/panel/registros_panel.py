"""Fachada: reexporta modules.panel.application.registros_panel (API estable)."""
from modules.panel.application.registros_panel import *  # noqa: F403
from modules.panel.application import registros_panel as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
