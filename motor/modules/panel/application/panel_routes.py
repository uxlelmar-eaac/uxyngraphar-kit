"""API del panel: fachada — helpers, handlers y tablas GET/POST."""
from __future__ import annotations

from . import panel_routes_helpers as _ayudas
from . import panel_routes_account as _cuenta
from . import panel_routes_remove as _quitar
from .panel_routes_tables import GET, POST

globals().update({k: v for k, v in vars(_ayudas).items() if not k.startswith("__")})
globals().update({k: v for k, v in vars(_cuenta).items() if not k.startswith("__")})
globals().update({k: v for k, v in vars(_quitar).items() if not k.startswith("__")})
AUDITADAS = _ayudas.AUDITADAS
