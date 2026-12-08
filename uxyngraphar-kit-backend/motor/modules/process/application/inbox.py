"""Human inbox — aggregate PENDIENTES.md (motor process core)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import cards, work_paths as wp


def collect(app_root: Path) -> dict[str, list[dict[str, str]]]:
    wp.ensure_layout(app_root)
    buckets: dict[str, list[dict[str, str]]] = {
        "preguntas_abiertas": [],
        "instrucciones_propuesta": [],
        "planes_propuesta": [],
        "planes_bloqueados": [],
        "herramientas_propuesta": [],
    }

    for path in sorted(wp.questions_root(app_root).rglob("PRE-*.md")):
        meta, _ = cards.read_card(path)
        if meta.get("estado") in {"abierta", "propuesta"}:
            buckets["preguntas_abiertas"].append(_item(meta, path))

    for path in sorted(wp.instructions_root(app_root).rglob("INS-*.md")):
        meta, _ = cards.read_card(path)
        if meta.get("estado") == "propuesta":
            buckets["instrucciones_propuesta"].append(_item(meta, path))

    for path in sorted(wp.plans_root(app_root).rglob("PLN-*.md")):
        meta, _ = cards.read_card(path)
        estado = meta.get("estado") or ""
        if estado == "propuesta":
            buckets["planes_propuesta"].append(_item(meta, path))
        elif estado == "bloqueada":
            buckets["planes_bloqueados"].append(_item(meta, path))

    for path in sorted(wp.tools_propuestas(app_root).glob("PRO-*.md")):
        meta, _ = cards.read_card(path)
        buckets["herramientas_propuesta"].append(_item(meta, path))

    return buckets


def _item(meta: dict, path: Path) -> dict[str, str]:
    return {
        "id": str(meta.get("id") or path.stem),
        "titulo": str(meta.get("titulo") or ""),
        "estado": str(meta.get("estado") or ""),
        "ruta": str(path),
    }


def render(app_root: Path) -> str:
    data = collect(app_root)

    def section(title: str, items: list[dict[str, str]]) -> str:
        if not items:
            return f"## {title}\n\n_ninguno_\n"
        lines = [f"## {title}\n"]
        for i in items:
            lines.append(f"- `{i['id']}` — {i['titulo'] or i['id']} ({i['estado']})")
        return "\n".join(lines) + "\n"

    parts = [
        f"# PENDIENTES (bandeja humana)\n\n> Regenerado por el motor. Actualizado: {cards.today_iso()}\n",
        section("Preguntas abiertas (PRE)", data["preguntas_abiertas"]),
        section("Instrucciones en propuesta (INS)", data["instrucciones_propuesta"]),
        section("Planes en propuesta (PLN)", data["planes_propuesta"]),
        section("Planes bloqueados", data["planes_bloqueados"]),
        section("Propuestas de herramienta (PRO)", data["herramientas_propuesta"]),
    ]
    return "\n".join(parts)


def refresh(app_root: Path) -> Path:
    wp.ensure_layout(app_root)
    path = wp.pendientes_path(app_root)
    path.write_text(render(app_root), encoding="utf-8")
    return path


def list_pending(app_root: Path) -> dict[str, Any]:
    data = collect(app_root)
    total = sum(len(v) for v in data.values())
    return {"total": total, "buckets": data, "ruta": str(wp.pendientes_path(app_root))}
