#!/usr/bin/env python3
"""Punto de entrada del kit: prepara sys.path y delega en el módulo real."""
from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent  # versiones/X.Y.Z/motor/ (instalada) o spanish/motor/ (repositorio)
sys.path[:0] = [str(RAIZ), str(RAIZ / "distribucion")]

import path_motor  # noqa: E402,F401  — side-effect: API plana

from modules.cli.application import uxyngraphar as _mod  # noqa: E402

_nombre = __name__
path_motor.enlazar(_nombre, _mod)

if _nombre == "__main__":
    if sys.stdout is not None:
        sys.stdout = _mod._SalidaPorLineas(sys.stdout)  # type: ignore[assignment]
    try:
        raise SystemExit(_mod.main())
    except KeyboardInterrupt:
        raise SystemExit(130) from None
