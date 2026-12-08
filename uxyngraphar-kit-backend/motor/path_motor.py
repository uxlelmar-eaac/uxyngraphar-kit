"""Put facades/ (by area), motor/, and distribucion/ on sys.path for the flat API."""
from __future__ import annotations

import sys
import types
from pathlib import Path

MOTOR = Path(__file__).resolve().parent
_AREAS = ("cli", "panel", "catalog", "repo", "device", "distribution", "process")


def setup() -> None:
    facades = MOTOR / "facades"
    front = [str(facades / a) for a in _AREAS if (facades / a).is_dir()]
    front += [str(MOTOR), str(MOTOR / "distribucion")]
    for p in reversed(front):
        if p not in sys.path:
            sys.path.insert(0, p)


class _Bridge(types.ModuleType):
    """Facade/shim whose state is the canonical module's.

    Patches and assignments (`repo._place = …`) land on the canonical module,
    where the functions read those names.
    """

    def __getattribute__(self, name):
        if name in {"_canonical", "_canonico"} or (name.startswith("__") and name.endswith("__")):
            if name == "_canonico":
                return object.__getattribute__(self, "_canonical")
            return object.__getattribute__(self, name)
        return getattr(object.__getattribute__(self, "_canonical"), name)

    def __setattr__(self, name, value):
        if name in {"_canonical", "_canonico"} or (name.startswith("__") and name.endswith("__")):
            if name == "_canonico":
                name = "_canonical"
            object.__setattr__(self, name, value)
        else:
            setattr(object.__getattribute__(self, "_canonical"), name, value)

    def __delattr__(self, name):
        if name.startswith("__") and name.endswith("__"):
            object.__delattr__(self, name)
        else:
            delattr(object.__getattribute__(self, "_canonical"), name)

    def __dir__(self):
        return sorted(set(dir(object.__getattribute__(self, "_canonical"))))


def bridge(name: str, canonical) -> None:
    """Make module `name` (being imported) share the canonical module."""
    mod = sys.modules[name]
    mod.__class__ = _Bridge
    object.__setattr__(mod, "_canonical", canonical)
    # `from module import *` reads __dict__ and skips __getattribute__.
    dest = object.__getattribute__(mod, "__dict__")
    for key, value in vars(canonical).items():
        if not key.startswith("__"):
            dest[key] = value


# 1.x Spanish aliases
poner = setup
enlazar = bridge
_Puente = _Bridge

setup()
