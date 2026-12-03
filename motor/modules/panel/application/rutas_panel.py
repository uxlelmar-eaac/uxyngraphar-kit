"""API del panel: fachada — helpers, handlers y tablas GET/POST."""
from __future__ import annotations

from . import rutas_panel_ayudas as _ayudas
from . import rutas_panel_cuenta as _cuenta
from . import rutas_panel_quitar as _quitar
from .rutas_panel_tablas import GET, POST

globals().update({k: v for k, v in vars(_ayudas).items() if not k.startswith("__")})
globals().update({k: v for k, v in vars(_cuenta).items() if not k.startswith("__")})
globals().update({k: v for k, v in vars(_quitar).items() if not k.startswith("__")})
