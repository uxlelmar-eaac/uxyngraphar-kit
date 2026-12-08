"""Native execution contracts INS-* (motor process core)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import cards, work_paths as wp


def _template(ins_id: str, title: str, acto: str, settings: dict, plan_id: str = "", step: str = "") -> str:
    max_files = settings.get("max_archivos_por_ins") or settings.get("max_archivos_por_lote", 5)
    max_docs = settings.get("max_docs_por_ins", 8)
    return f"""---
id: {ins_id}
titulo: {title}
estado: propuesta
acto: {acto}
plan_id: {plan_id or "—"}
paso: {step or "—"}
creado: {cards.today_iso()}
actualizado: {cards.today_iso()}
---

# {title}

## Objetivo

{{{{resultado verificable del lote}}}}

## Anclas (máx. {max_files} archivos de código)

- `ruta/archivo` — {{{{por qué}}}}

## Lectura mínima (máx. {max_docs} docs)

- {{{{doc o área}}}}

## Fuera de alcance

- {{{{qué no tocar}}}}

## Criterio de salida

- {{{{sí/no observable}}}}

## Verificación

- `comando exacto`
"""


def create_instruction(
    app_root: Path,
    title: str,
    *,
    acto: str = "editar",
    slug: str | None = None,
    plan_id: str = "",
    step: str = "",
    body: str | None = None,
) -> dict[str, Any]:
    wp.ensure_layout(app_root)
    settings = wp.load_settings(app_root)
    slug = cards.slugify(slug or title)
    ins_id = f"{wp.INS_PREFIX}-{cards.today_stamp()}-{slug}"
    folder = wp.instructions_root(app_root) / wp.state_folder("propuesta")
    path = folder / f"{ins_id}.md"
    if path.exists():
        raise FileExistsError(f"Ya existe {ins_id}")
    meta = {
        "id": ins_id,
        "titulo": title.strip() or ins_id,
        "estado": "propuesta",
        "acto": acto,
        "plan_id": plan_id or "—",
        "paso": step or "—",
        "creado": cards.today_iso(),
    }
    if body is None:
        text = _template(ins_id, meta["titulo"], acto, settings, plan_id, step)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    else:
        cards.write_card(path, meta, body)
    return {"id": ins_id, "ruta": str(path), "estado": "propuesta", "acto": acto}


def approve(app_root: Path, ins_id: str, *, human: bool = False) -> dict[str, Any]:
    if not human:
        raise ValueError("Aprobar una instrucción requiere --humano.")
    path = cards.find_card(wp.instructions_root(app_root), ins_id)
    meta, body = cards.read_card(path)
    if meta.get("estado") not in {"propuesta", "aprobada"}:
        raise ValueError(f"Solo se aprueban INS en propuesta (ahora: {meta.get('estado')})")
    if "{{" in body:
        raise ValueError("Quedan marcadores {{…}} por rellenar.")
    anchors = [ln for ln in body.splitlines() if ln.strip().startswith("- `") and "`" in ln[3:]]
    settings = wp.load_settings(app_root)
    max_files = int(settings.get("max_archivos_por_ins") or settings.get("max_archivos_por_lote", 5))
    if len(anchors) > max_files:
        raise ValueError(f"Demasiadas anclas ({len(anchors)} > {max_files}).")
    if settings.get("require_act_on_instructions", True) and not (meta.get("acto") or "").strip():
        raise ValueError("La instrucción debe declarar acto.")
    meta["estado"] = "en-curso"
    path = cards.move_card(path, wp.instructions_root(app_root) / wp.state_folder("en-curso"))
    cards.write_card(path, meta, body)
    _touch_session(app_root)
    return {"id": ins_id, "estado": "en-curso", "ruta": str(path), "acto": meta.get("acto")}


def close(app_root: Path, ins_id: str) -> dict[str, Any]:
    path = cards.find_card(wp.instructions_root(app_root), ins_id)
    meta, body = cards.read_card(path)
    meta["estado"] = "hecha"
    path = cards.move_card(path, wp.instructions_root(app_root) / wp.state_folder("hecha"))
    cards.write_card(path, meta, body)
    _touch_session(app_root)
    return {"id": ins_id, "estado": "hecha", "ruta": str(path)}


def list_instructions(app_root: Path) -> list[dict[str, Any]]:
    wp.ensure_layout(app_root)
    out = []
    for path in sorted(wp.instructions_root(app_root).rglob("INS-*.md")):
        meta, _ = cards.read_card(path)
        out.append({
            "id": meta.get("id") or path.stem,
            "titulo": meta.get("titulo") or "",
            "estado": meta.get("estado") or "",
            "acto": meta.get("acto") or "",
            "plan_id": meta.get("plan_id") or "",
            "ruta": str(path),
        })
    return out


def status(app_root: Path, ins_id: str) -> dict[str, Any]:
    path = cards.find_card(wp.instructions_root(app_root), ins_id)
    meta, body = cards.read_card(path)
    return {
        "id": meta.get("id") or ins_id,
        "titulo": meta.get("titulo") or "",
        "estado": meta.get("estado") or "",
        "acto": meta.get("acto") or "",
        "plan_id": meta.get("plan_id") or "",
        "paso": meta.get("paso") or "",
        "ruta": str(path),
        "contexto": body.strip()[:4000],
    }


def context_pack(app_root: Path, ins_id: str) -> dict[str, Any]:
    data = status(app_root, ins_id)
    if data["estado"] not in {"aprobada", "en-curso"}:
        raise ValueError(f"INS {ins_id} no está autorizada (estado: {data['estado']})")
    return {
        **data,
        "instruccion": "Ejecuta solo las anclas de esta INS; no improvises fuera de alcance. R-16: no marques hecha sin verificar.",
    }


def from_plan_batch(app_root: Path, plan_id: str, step: str, packet_text: str) -> dict[str, Any]:
    """Create an INS propuesta from a planner batch packet."""
    title = f"Lote {plan_id} paso {step}"
    body = f"""## Objetivo

Ejecutar el paso `{step}` del plan `{plan_id}`.

## Anclas (máx. 5 archivos de código)

(ver paquete del plan)

## Paquete del plan

{packet_text.strip()}

## Fuera de alcance

- Cualquier archivo no listado en el paso del plan

## Criterio de salida

- Verificación del paso del plan en verde

## Verificación

- La indicada en el paso del plan
"""
    created = create_instruction(
        app_root, title, acto="editar",
        slug=f"{plan_id.lower()}-{step.replace('.', '-')}",
        plan_id=plan_id, step=step, body=body,
    )
    return created


def _touch_session(app_root: Path) -> None:
    try:
        from . import session_state

        session_state.refresh(app_root)
    except Exception:
        pass


# aliases
nuevo, aprobar, cerrar, listar, estado, contexto = (
    create_instruction, approve, close, list_instructions, status, context_pack,
)
