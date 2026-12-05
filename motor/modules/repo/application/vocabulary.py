"""`uxyngraphar naming migrate`: migrates project cards from legacy status names to `NOMENCLATURA.md`.

Dry-run by default. When applied, acquires the project lock, backs up affected work folders outside
the repo, rewrites frontmatter `status:`, moves cards between status folders, and rolls back on error.
"""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

import generate
import specification as spec
import transaction
import uxyn_fichas as cards_mod  # _base/scripts/uxyn/ added to sys.path by specification

base = spec.base
TABLE_PATH = Path(__file__).resolve().parents[3] / "common" / "config" / "vocabulario.json"


def migrations_table() -> dict[str, dict[str, str]]:
    """Return `{system_id: {legacy_status: new_status}}`."""
    path = TABLA if TABLA != _ORIG_TABLE_PATH else TABLE_PATH
    return json.loads(path.read_text(encoding="utf-8"))["migraciones"]


def build_plan(app_root: Path, extra: dict[str, dict[str, str]] | None = None) -> list[dict]:
    """Return one planned change per legacy card: `{sistema, ficha, antes, despues, origen, destino}`."""
    app_root = Path(app_root).resolve()
    mig_fn = migraciones if migraciones is not _ORIG_MIGRATIONS else migrations_table
    table = mig_fn()
    for system_id, mapping in (extra or {}).items():
        table[system_id] = {**table.get(system_id, {}), **mapping}
    changes = []
    for manifest in generate.instalados(app_root):
        if manifest["id"] not in table:
            continue
        mapping = table[manifest["id"]]
        system_dir = app_root / base.CARPETA_SISTEMAS_DE_GOBERNANZA / manifest["id"]
        for card in cards_mod.listar(system_dir):
            if card.status not in mapping:
                continue
            new_status = mapping[card.status]
            card_spec = manifest.get("fichas", {}).get(card.tipo, {})
            destination = card.ruta
            if card_spec.get("estados") and new_status in card_spec["estados"]:
                cards_root = (base.carpeta_trabajo(system_dir, crear=False) / card_spec.get("carpeta", ".")).resolve()
                if card.ruta.resolve().parent.parent == cards_root:
                    destination = cards_root / card_spec["estados"][new_status] / card.ruta.name
            changes.append({
                "sistema": manifest["id"], "ficha": card.id, "antes": card.status, "despues": new_status,
                "origen": card.ruta.relative_to(app_root).as_posix(),
                "destino": destination.relative_to(app_root).as_posix(),
            })
    return changes


def pending_count(app_root: Path) -> int:
    """Return how many project cards still have a legacy status (0 if none)."""
    try:
        return len(build_plan(app_root))
    except (OSError, ValueError):
        return 0


def _apply_change(app_root: Path, change: dict) -> None:
    src, dst = app_root / change["origen"], app_root / change["destino"]
    updated = base.escribir_campo(src.read_text(encoding="utf-8"), "status", change["despues"])
    if dst != src:
        if dst.exists():
            raise FileExistsError(f"{change['destino']} ya existe: renombra una de las dos fichas y vuelve a migrar")
        dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(updated, encoding="utf-8")
    if dst != src:
        src.unlink()


def apply_migration(app_root: Path, extra: dict[str, dict[str, str]] | None = None) -> dict:
    """Apply the vocabulary migration with backup and rollback; return `{"cambios", "respaldo"}`."""
    app_root = Path(app_root).resolve()
    with transaction.candado(app_root, "nomenclatura migrar"):
        changes = build_plan(app_root, extra)
        if not changes:
            return {"cambios": [], "respaldo": ""}
        backup_dir = transaction.carpeta_respaldos(app_root) / f"vocabulario-{time.strftime('%Y%m%d-%H%M%S')}"
        work_root = app_root / base.CARPETA_TRABAJO
        affected = sorted({change["sistema"] for change in changes})
        for system_id in affected:
            shutil.copytree(work_root / system_id, backup_dir / system_id)
        apply_fn = _aplicar_cambio if _aplicar_cambio is not _ORIG_APPLY_CHANGE else _apply_change
        try:
            for change in changes:
                apply_fn(app_root, change)
        except BaseException:
            for system_id in affected:
                transaction.borrar(work_root / system_id)
                shutil.copytree(backup_dir / system_id, work_root / system_id)
            raise
        (backup_dir / "cambios.json").write_text(json.dumps(changes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return {"cambios": changes, "respaldo": str(backup_dir)}


# 1.x compatibility aliases
esp, generar, transaccion, fichas = spec, generate, transaction, cards_mod
TABLA, _ORIG_TABLE_PATH = TABLE_PATH, TABLE_PATH
_aplicar_cambio, _ORIG_APPLY_CHANGE = _apply_change, _apply_change
migraciones, _ORIG_MIGRATIONS = migrations_table, migrations_table
plan, pendientes, aplicar = build_plan, pending_count, apply_migration
