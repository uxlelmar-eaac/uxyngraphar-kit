"""Coloca fachadas/ (por área), motor/ y distribucion/ en sys.path para la API plana."""
from __future__ import annotations

import sys
from pathlib import Path

MOTOR = Path(__file__).resolve().parent
_AREAS = ("cli", "panel", "catalogo", "repo", "equipo", "distribucion")


def poner() -> None:
    fachadas = MOTOR / "fachadas"
    delante = [str(fachadas / a) for a in _AREAS if (fachadas / a).is_dir()]
    delante += [str(MOTOR), str(MOTOR / "distribucion")]
    for p in reversed(delante):
        if p not in sys.path:
            sys.path.insert(0, p)


poner()
