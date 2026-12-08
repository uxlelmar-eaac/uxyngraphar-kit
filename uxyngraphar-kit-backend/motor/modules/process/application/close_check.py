"""verificar-cierre — R-16 gate before ending a work turn (motor process core)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import cards, session_state, work_paths as wp
from . import inbox as inbox_mod


def verify(app_root: Path) -> dict[str, Any]:
    """
    Check closure invariants:
    - Done INS must declare acto and have minimum exit criteria text
    - No R-16 violation: applied effect + still pending (propuesta with en-curso sibling ambiguity)
    - Open PRE noted as blockers
    - Refresh ESTADO + PENDIENTES
    """
    wp.ensure_layout(app_root)
    issues: list[str] = []
    warnings: list[str] = []
    ok_items: list[str] = []

    for path in sorted(wp.instructions_root(app_root).rglob("INS-*.md")):
        meta, body = cards.read_card(path)
        estado = meta.get("estado") or ""
        acto = (meta.get("acto") or "").strip()
        ins_id = meta.get("id") or path.stem

        if estado == "hecha":
            if not acto or acto == "—":
                issues.append(f"{ins_id}: hecha sin acto declarado")
            if "## Criterio de salida" not in body and "## Verificación" not in body:
                warnings.append(f"{ins_id}: hecha sin sección de salida/verificación")
            else:
                ok_items.append(f"{ins_id}: cierre documental OK")
        if estado == "en-curso":
            warnings.append(f"{ins_id}: aún en-curso — cerrar o dejar explícito en PENDIENTES")
        # R-16: effect claimed + still propuesta is inconsistent if body says "aplicado"/"hecho"
        if estado == "propuesta":
            low = body.lower()
            if "efecto aplicado" in low or "ya aplicado" in low or "merged" in low:
                issues.append(f"{ins_id}: R-16 — marca de efecto aplicado con ficha aún en propuesta")

    for path in sorted(wp.plans_root(app_root).rglob("PLN-*.md")):
        meta, _ = cards.read_card(path)
        if meta.get("estado") == "en-curso":
            warnings.append(f"{meta.get('id') or path.stem}: plan en-curso — avanzar o bloquear con motivo")

    open_pre = []
    for path in sorted(wp.questions_root(app_root).rglob("PRE-*.md")):
        meta, _ = cards.read_card(path)
        if meta.get("estado") in {"abierta", "propuesta"}:
            open_pre.append(meta.get("id") or path.stem)
            warnings.append(f"{meta.get('id') or path.stem}: PRE abierta")

    passed = len(issues) == 0
    summary = "OK" if passed else "FALLA"
    last_close = f"{cards.today_iso()} — {summary} ({len(issues)} issues, {len(warnings)} warnings)"
    session_state.refresh(app_root, last_close=last_close)
    inbox_mod.refresh(app_root)

    return {
        "ok": passed,
        "summary": summary,
        "issues": issues,
        "warnings": warnings,
        "ok_items": ok_items,
        "pre_abiertas": open_pre,
        "estado": str(wp.estado_path(app_root)),
        "pendientes": str(wp.pendientes_path(app_root)),
    }
