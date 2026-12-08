"""Coloca facades/ (por área), motor/ y distribucion/ en sys.path para la API plana."""
from __future__ import annotations

import sys
import types
from pathlib import Path

MOTOR = Path(__file__).resolve().parent
_AREAS = ("cli", "panel", "catalog", "repo", "device", "distribution", "process")


def poner() -> None:
    fachadas = MOTOR / "facades"
    delante = [str(fachadas / a) for a in _AREAS if (fachadas / a).is_dir()]
    delante += [str(MOTOR), str(MOTOR / "distribucion")]
    for p in reversed(delante):
        if p not in sys.path:
            sys.path.insert(0, p)


class _Puente(types.ModuleType):
    """Fachada o shim cuyo estado es el del módulo canónico.

    Un parche o una asignación (`repo._colocar = …`, `remoto._caido_hasta = 0`) cae en el canónico,
    que es donde las funciones leen esos nombres.
    """

    def __getattribute__(self, name):
        if name == "_canonico" or (name.startswith("__") and name.endswith("__")):
            return object.__getattribute__(self, name)
        return getattr(object.__getattribute__(self, "_canonico"), name)

    def __setattr__(self, name, value):
        if name == "_canonico" or (name.startswith("__") and name.endswith("__")):
            object.__setattr__(self, name, value)
        else:
            setattr(object.__getattribute__(self, "_canonico"), name, value)

    def __delattr__(self, name):
        if name.startswith("__") and name.endswith("__"):
            object.__delattr__(self, name)
        else:
            delattr(object.__getattribute__(self, "_canonico"), name)

    def __dir__(self):
        return sorted(set(dir(object.__getattribute__(self, "_canonico"))))


def enlazar(nombre: str, canonico) -> None:
    """Hace que el módulo `nombre` (el que se está importando) comparta el canónico."""
    mod = sys.modules[nombre]
    mod.__class__ = _Puente
    object.__setattr__(mod, "_canonico", canonico)
    # `from modulo import *` lee __dict__ y no pasa por __getattribute__.
    destino = object.__getattribute__(mod, "__dict__")
    for clave, valor in vars(canonico).items():
        if not clave.startswith("__"):
            destino[clave] = valor


poner()
