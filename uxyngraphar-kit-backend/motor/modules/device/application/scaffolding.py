"""Project scaffolding helper (`uxyngraphar andamiar`). Never overwrites existing files.

Delegates to the portable `scripts/uxyn/andamiar.py` logic so engine and system stay identical.
"""
from __future__ import annotations

from pathlib import Path

import especificacion as spec
import andamiar  # noqa: E402,I001

base = spec.base


def installed_system(app_root: Path, system_id: str) -> Path:
    folder = Path(app_root).resolve() / base.CARPETA_SISTEMAS_DE_GOBERNANZA / system_id
    if not (folder / base.MANIFIESTO).is_file():
        raise FileNotFoundError(f"\u00ab{system_id}\u00bb no est\u00e1 instalado en {app_root}")
    return folder


def variants(app_root: Path, system_id: str) -> dict:
    return andamiar.variantes(installed_system(app_root, system_id))


def preview(app_root: Path, system_id: str, variant: str, name: str) -> list[tuple[str, bool]]:
    root = Path(app_root).resolve()
    return [
        (target.relative_to(root).as_posix(), exists)
        for target, _, exists in andamiar.plan(installed_system(root, system_id), variant, name, root)
    ]


def apply(app_root: Path, system_id: str, variant: str, name: str) -> tuple[list[str], list[str]]:
    root = Path(app_root).resolve()
    created, skipped = andamiar.aplicar(installed_system(root, system_id), variant, name, root)
    return [f.relative_to(root).as_posix() for f in created], [f.relative_to(root).as_posix() for f in skipped]


# 1.x compatibility aliases
esp = spec
sistema_instalado, variantes, simular, aplicar = installed_system, variants, preview, apply
