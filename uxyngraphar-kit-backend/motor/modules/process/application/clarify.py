"""Native clarification questions PRE-* (motor process core)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import cards, work_paths as wp


def _template(pre_id: str, title: str, question: str, act_hint: str = "") -> str:
    return f"""---
id: {pre_id}
titulo: {title}
estado: abierta
acto_sugerido: {act_hint or "—"}
creado: {cards.today_iso()}
actualizado: {cards.today_iso()}
---

# {title}

## Pregunta

{question.strip() or "{{{{duda a resolver antes de planificar o ejecutar}}}}"}

## Contexto

{{{{pedido original / por qué hay ambigüedad}}}}

## Respuesta

{{{{pendiente — rellenar al resolver}}}}
"""


def open_question(
    app_root: Path,
    title: str,
    *,
    question: str = "",
    act_hint: str = "",
    slug: str | None = None,
    body: str | None = None,
) -> dict[str, Any]:
    wp.ensure_layout(app_root)
    slug = cards.slugify(slug or title)
    pre_id = f"{wp.PRE_PREFIX}-{cards.today_stamp()}-{slug}"
    folder = wp.questions_root(app_root) / wp.state_folder("abierta")
    path = folder / f"{pre_id}.md"
    if path.exists():
        raise FileExistsError(f"Ya existe {pre_id}")
    text = body if body is not None else _template(pre_id, title.strip() or pre_id, question, act_hint)
    if body is not None and not text.startswith("---"):
        meta = {
            "id": pre_id, "titulo": title, "estado": "abierta",
            "acto_sugerido": act_hint or "—", "creado": cards.today_iso(),
        }
        cards.write_card(path, meta, text)
    else:
        path.write_text(text if text.startswith("---") else _template(pre_id, title, question, act_hint), encoding="utf-8")
    _touch_session(app_root)
    return {"id": pre_id, "ruta": str(path), "estado": "abierta"}


def list_questions(app_root: Path, *, only_open: bool = False) -> list[dict[str, Any]]:
    wp.ensure_layout(app_root)
    out = []
    for path in sorted(wp.questions_root(app_root).rglob("PRE-*.md")):
        meta, _ = cards.read_card(path)
        estado = meta.get("estado") or ""
        if only_open and estado not in {"abierta", "propuesta"}:
            continue
        out.append({
            "id": meta.get("id") or path.stem,
            "titulo": meta.get("titulo") or "",
            "estado": estado,
            "acto_sugerido": meta.get("acto_sugerido") or "",
            "ruta": str(path),
        })
    return out


def resolve(app_root: Path, pre_id: str, *, human: bool = False, answer: str = "") -> dict[str, Any]:
    if not human:
        raise ValueError("Resolver una pregunta requiere --humano.")
    path = cards.find_card(wp.questions_root(app_root), pre_id)
    meta, body = cards.read_card(path)
    if meta.get("estado") not in {"abierta", "propuesta"}:
        raise ValueError(f"PRE no está abierta (ahora: {meta.get('estado')})")
    if answer.strip():
        marker = "## Respuesta"
        if marker in body:
            pre, _, _post = body.partition(marker)
            body = pre + marker + "\n\n" + answer.strip() + "\n"
        else:
            body = body.rstrip() + f"\n\n## Respuesta\n\n{answer.strip()}\n"
    meta["estado"] = "resuelta"
    path = cards.move_card(path, wp.questions_root(app_root) / wp.state_folder("resuelta"))
    cards.write_card(path, meta, body)
    _touch_session(app_root)
    return {"id": pre_id, "estado": "resuelta", "ruta": str(path)}


def discard(app_root: Path, pre_id: str, *, human: bool = False) -> dict[str, Any]:
    if not human:
        raise ValueError("Descartar una pregunta requiere --humano.")
    path = cards.find_card(wp.questions_root(app_root), pre_id)
    meta, body = cards.read_card(path)
    meta["estado"] = "descartada"
    path = cards.move_card(path, wp.questions_root(app_root) / wp.state_folder("descartada"))
    cards.write_card(path, meta, body)
    _touch_session(app_root)
    return {"id": pre_id, "estado": "descartada", "ruta": str(path)}


def has_blocking_open(app_root: Path) -> bool:
    return bool(list_questions(app_root, only_open=True))


def _touch_session(app_root: Path) -> None:
    try:
        from . import session_state

        session_state.refresh(app_root)
    except Exception:
        pass


abrir, listar, resolver, descartar = open_question, list_questions, resolve, discard
