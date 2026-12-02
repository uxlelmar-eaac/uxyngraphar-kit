"""Fachada: reexporta modules.panel.application.rutas_panel (API estable)."""
from modules.panel.application.rutas_panel import *  # noqa: F403
from modules.panel.application import rutas_panel as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})
