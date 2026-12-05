"""Panel API facade: helpers, handlers, and GET/POST dispatch tables."""
from __future__ import annotations

from . import panel_routes_account as _account
from . import panel_routes_helpers as _helpers
from . import panel_routes_remove as _remove
from .panel_routes_tables import GET, POST  # noqa: F401

globals().update({k: v for k, v in vars(_helpers).items() if not k.startswith("__")})
globals().update({k: v for k, v in vars(_account).items() if not k.startswith("__")})
globals().update({k: v for k, v in vars(_remove).items() if not k.startswith("__")})
AUDITED_ROUTES = _helpers.AUDITED_ROUTES
AUDITADAS = _helpers.AUDITADAS
