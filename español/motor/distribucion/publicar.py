"""Fachada: reexporta modules.distribucion.application.publicar."""
import sys
from pathlib import Path as _P
_MOTOR = _P(__file__).resolve().parents[1]
if str(_MOTOR) not in sys.path:
    sys.path.insert(0, str(_MOTOR))
import path_motor  # noqa: F401
from modules.distribucion.application.publicar import *  # noqa: F403
from modules.distribucion.application import publicar as _mod
globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})

if __name__ == "__main__":
    raise SystemExit(_mod.main())
