"""Spanish 1.x alias → publish (safe for importlib file-location loaders)."""
from __future__ import annotations

import sys
from pathlib import Path

_MOTOR = Path(__file__).resolve().parents[1]
if str(_MOTOR) not in sys.path:
    sys.path.insert(0, str(_MOTOR))
if str(_MOTOR / "distribucion") not in sys.path:
    sys.path.insert(0, str(_MOTOR / "distribucion"))

import path_motor  # noqa: E402,F401
from modules.distribution.application import publish as _mod  # noqa: E402

globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})

if __name__ == "__main__":
    from modules.distribution.application.publish import main
    raise SystemExit(main())
