"""CI and git integration for `uxyngraphar verify`: GitHub Actions workflow and pre-commit hook.

Added by default since 1.7.0 when registering a git project (opt-out: `UXYNGRAPHAR_NO_INTEGRATION=1`
or `projects.add(..., integracion=False)`). Only touches files carrying the uxyngraphar marker.
"""

from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path

MARKER = "uxyngraphar-integracion"
WORKFLOW_PATH = ".github/workflows/uxyngraphar-verificar.yml"
INTEGRATION_TYPES = ("workflow", "precommit")
INSTALLER_URL = "https://github.com/uxlelmar-eaac/uxyngraphar-kit/releases/latest/download/instalar-uxyngraphar.py"

WORKFLOW_TEXT = f"""# {MARKER}: lo añadió uxyngraphar a petición de la persona; se quita desde el panel o con «uxyngraphar integracion quitar workflow».
# Ejecuta las verificaciones de los sistemas de .uxyngraphar/ en cada push y PR. Salida: 0 bien, 1 problemas, 2 error.
name: uxyngraphar verificar

on:
  push:
  pull_request:

permissions:
  contents: read

jobs:
  verificar:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      - uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0
        with:
          python-version: "3.13"
      - name: Instalar uxyngraphar
        env:
          UXYNGRAPHAR_CONSOLA: "1"
          UXYNGRAPHAR_SIN_ACCESOS: "1"
          UXYNGRAPHAR_SIN_PATH: "1"
        run: curl -fsSL {INSTALLER_URL} | python3 -
      - name: Verificaciones de los sistemas
        run: ~/.uxyngraphar/bin/uxyngraphar verificar --repo . --formato json --trabajos 4
"""

PRECOMMIT_TEXT = f"""#!/bin/sh
# {MARKER}: lo añadió uxyngraphar a petición de la persona; se quita desde el panel o con «uxyngraphar integracion quitar precommit».
# Antes de cada commit, las verificaciones de los sistemas de .uxyngraphar/ (si uxyngraphar no está instalado, no hace nada).
command -v uxyngraphar >/dev/null 2>&1 || exit 0
exec uxyngraphar verificar --repo "$(git rev-parse --show-toplevel)" --trabajos 4
"""


def _hook_path(root: Path) -> Path | None:
    proc = subprocess.run(["git", "rev-parse", "--git-path", "hooks"], cwd=root, capture_output=True, text=True, timeout=30)
    if proc.returncode != 0:
        return None
    hooks_dir = Path(proc.stdout.strip())
    return (hooks_dir if hooks_dir.is_absolute() else (root / hooks_dir)).resolve() / "pre-commit"


def _target_path(root: Path, kind: str) -> Path:
    if kind not in INTEGRATION_TYPES:
        raise ValueError(f"tipo de integración: uno de {', '.join(INTEGRATION_TYPES)}")
    if kind == "workflow":
        return Path(root) / WORKFLOW_PATH
    hook = _hook_path(Path(root))
    if hook is None:
        raise ValueError("el proyecto no es un repositorio git: no hay ganchos que añadir")
    return hook


def _is_ours(path: Path) -> bool:
    try:
        return path.is_file() and MARKER in path.read_text(encoding="utf-8", errors="replace")[:400]
    except OSError:
        return False


def status(root: Path) -> dict[str, bool]:
    result = {}
    for kind in INTEGRATION_TYPES:
        try:
            result[kind] = _is_ours(_target_path(root, kind))
        except ValueError:
            result[kind] = False
    return result


def add_integration(root: Path, kind: str) -> str:
    target = _target_path(root, kind)
    if target.exists() and not _is_ours(target):
        raise FileExistsError(f"ya existe {target} y no es de uxyngraphar: no lo sobrescribo")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(WORKFLOW_TEXT if kind == "workflow" else PRECOMMIT_TEXT, encoding="utf-8", newline="\n")
    if kind == "precommit" and os.name != "nt":
        target.chmod(target.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return str(target)


def remove_integration(root: Path, kind: str) -> bool:
    target = _target_path(root, kind)
    if not _is_ours(target):
        return False
    target.unlink()
    return True


def remove_all(root: Path) -> list[str]:
    return [kind for kind in INTEGRATION_TYPES if status(root).get(kind) and remove_integration(root, kind)]


# 1.x compatibility aliases
MARCA, WORKFLOW, TIPOS, INSTALADOR = MARKER, WORKFLOW_PATH, INTEGRATION_TYPES, INSTALLER_URL
TEXTO_WORKFLOW, TEXTO_PRECOMMIT = WORKFLOW_TEXT, PRECOMMIT_TEXT
estado, agregar, quitar, quitar_todas = status, add_integration, remove_integration, remove_all
