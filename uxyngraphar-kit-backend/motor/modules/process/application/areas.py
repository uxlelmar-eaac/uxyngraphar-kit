"""Minimal area map ARE-* + AREAS.md (motor process core)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import cards, work_paths as wp


def _template(are_id: str, title: str, purpose: str) -> str:
    return f"""---
id: {are_id}
titulo: {title}
estado: vigente
creado: {cards.today_iso()}
actualizado: {cards.today_iso()}
---

# {title}

## Propósito

{purpose.strip() or "{{{{qué gobierna o describe esta área del repo}}}}"}

## Fronteras

- Incluye: {{{{…}}}}
- Excluye: {{{{…}}}}

## Lectura mínima

- {{{{docs / entrypoints}}}}

## Anclas de código

- `ruta/` — {{{{por qué}}}}
"""


def upsert(
    app_root: Path,
    title: str,
    *,
    purpose: str = "",
    slug: str | None = None,
    body: str | None = None,
) -> dict[str, Any]:
    wp.ensure_layout(app_root)
    slug = cards.slugify(slug or title)
    are_id = f"{wp.ARE_PREFIX}-{slug}"
    path = wp.areas_root(app_root) / f"{are_id}.md"
    if path.exists() and body is None and not purpose:
        meta, _ = cards.read_card(path)
        return {"id": are_id, "ruta": str(path), "estado": meta.get("estado") or "vigente", "updated": False}
    text = body if body is not None else _template(are_id, title.strip() or are_id, purpose)
    if body is not None and not text.startswith("---"):
        meta = {"id": are_id, "titulo": title, "estado": "vigente", "creado": cards.today_iso()}
        cards.write_card(path, meta, text)
    else:
        path.write_text(text if text.startswith("---") else _template(are_id, title, purpose), encoding="utf-8")
    refresh_index(app_root)
    return {"id": are_id, "ruta": str(path), "estado": "vigente", "updated": True}


def list_areas(app_root: Path) -> list[dict[str, str]]:
    wp.ensure_layout(app_root)
    out = []
    for path in sorted(wp.areas_root(app_root).glob("ARE-*.md")):
        meta, _ = cards.read_card(path)
        out.append({
            "id": meta.get("id") or path.stem,
            "titulo": meta.get("titulo") or "",
            "estado": meta.get("estado") or "",
            "ruta": str(path),
        })
    return out


def find_for_text(app_root: Path, texto: str) -> list[dict[str, str]]:
    text = (texto or "").lower()
    hits = []
    for item in list_areas(app_root):
        tokens = [t for t in cards.slugify(item["titulo"] or item["id"]).split("-") if len(t) > 2]
        if any(t in text for t in tokens) or item["id"].lower() in text:
            hits.append(item)
    return hits


def refresh_index(app_root: Path) -> Path:
    wp.ensure_layout(app_root)
    areas = list_areas(app_root)
    lines = [
        f"# AREAS\n",
        f"> Mapa mínimo del repo (motor). Actualizado: {cards.today_iso()}\n",
    ]
    if not areas:
        lines.append("_sin áreas — crear con `uxyngraphar area nuevo`_\n")
    else:
        for a in areas:
            lines.append(f"- `{a['id']}` — {a['titulo'] or a['id']}")
    path = wp.areas_index_path(app_root)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


nuevo, listar, indexar = upsert, list_areas, refresh_index
