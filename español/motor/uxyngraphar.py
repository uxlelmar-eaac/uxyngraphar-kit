#!/usr/bin/env python3
"""Punto de entrada del kit: prepara sys.path y delega en el módulo real."""
from __future__ import annotations

import path_motor  # noqa: F401  — side-effect: API plana
import sys

from modules.cli.application.uxyngraphar import main, _SalidaPorLineas

if __name__ == "__main__":
    if sys.stdout is not None:
        sys.stdout = _SalidaPorLineas(sys.stdout)  # type: ignore[assignment]
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130) from None
