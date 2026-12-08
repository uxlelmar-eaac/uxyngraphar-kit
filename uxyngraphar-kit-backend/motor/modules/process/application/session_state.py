"""Regenerate ESTADO.md — session orientation for agents (motor process core)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import cards, work_paths as wp


def _list_by_glob(root: Path, pattern: str, estado_key: str = "estado") -> list[dict[str, str]]:
    if not root.exists():
        return []
    out = []
    for path in sorted(root.rglob(pattern)):
        try:
            meta, _ = cards.read_card(path)
        except Exception:
            continue
        out.append({
            "id": str(meta.get("id") or path.stem),
            "titulo": str(meta.get("titulo") or ""),
            "estado": str(meta.get(estado_key) or ""),
            "ruta": str(path),
        })
    return out


def snapshot(app_root: Path) -> dict[str, Any]:
    wp.ensure_layout(app_root)
    planes = _list_by_glob(wp.plans_root(app_root), "PLN-*.md")
    ins = _list_by_glob(wp.instructions_root(app_root), "INS-*.md")
    pre = _list_by_glob(wp.questions_root(app_root), "PRE-*.md")
    her = _list_by_glob(wp.tools_vigentes(app_root), "HER-*.md")
    pro = _list_by_glob(wp.tools_propuestas(app_root), "PRO-*.md")

    def _active(items: list[dict[str, str]], states: set[str]) -> list[dict[str, str]]:
        return [i for i in items if i["estado"] in states]

    return {
        "planes_en_curso": _active(planes, {"en-curso", "bloqueada"}),
        "planes_propuesta": _active(planes, {"propuesta"}),
        "ins_activa": _active(ins, {"en-curso", "aprobada"}),
        "ins_propuesta": _active(ins, {"propuesta"}),
        "pre_abiertas": _active(pre, {"abierta", "propuesta"}),
        "her_vigentes": her,
        "pro_herramientas": pro,
        "ultimo_cierre": _read_last_close(app_root),
    }


def _read_last_close(app_root: Path) -> str:
    path = wp.estado_path(app_root)
    if not path.exists():
        return "—"
    text = path.read_text(encoding="utf-8")
    marker = "## Último cierre"
    if marker not in text:
        return "—"
    section = text.split(marker, 1)[1]
    line = section.strip().splitlines()[0] if section.strip() else "—"
    return line.lstrip("- ").strip() or "—"


def render(app_root: Path, *, last_close: str | None = None) -> str:
    data = snapshot(app_root)
    if last_close is not None:
        data["ultimo_cierre"] = last_close

    def bullets(items: list[dict[str, str]], empty: str = "_ninguno_") -> str:
        if not items:
            return empty
        lines = []
        for i in items:
            label = i["titulo"] or i["id"]
            lines.append(f"- `{i['id']}` — {label} ({i['estado'] or '—'})")
        return "\n".join(lines)

    return f"""# ESTADO de sesión

> Regenerado por el motor. Leer al inicio de cada turno (paso 0).
> Actualizado: {cards.today_iso()}

## Planes en curso

{bullets(data["planes_en_curso"])}

## Planes en propuesta

{bullets(data["planes_propuesta"])}

## Instrucción activa

{bullets(data["ins_activa"])}

## Instrucciones en propuesta

{bullets(data["ins_propuesta"])}

## Preguntas abiertas (PRE)

{bullets(data["pre_abiertas"])}

## Herramientas vigentes (HER)

{bullets(data["her_vigentes"])}

## Propuestas de herramienta (PRO)

{bullets(data["pro_herramientas"])}

## Último cierre

- {data["ultimo_cierre"]}

## Siguiente paso sugerido

1. Si hay PRE abiertas → resolver con humano antes de planificar/ejecutar.
2. Si hay INS en propuesta → pedir `instruccion aprobar --humano`.
3. Si hay INS en-curso → ejecutar anclas y luego `instruccion cerrar` + `verificar-cierre`.
4. Si no hay trabajo activo → clasificar el pedido del usuario (`vinculador clasificar`).
"""


def refresh(app_root: Path, *, last_close: str | None = None) -> Path:
    wp.ensure_layout(app_root)
    path = wp.estado_path(app_root)
    # Preserve previous last_close unless overridden
    prev = None
    if last_close is None and path.exists():
        prev = _read_last_close(app_root)
        if prev == "—":
            prev = None
    text = render(app_root, last_close=last_close if last_close is not None else prev)
    path.write_text(text, encoding="utf-8")
    return path


def read_or_create(app_root: Path) -> str:
    path = wp.estado_path(app_root)
    if not path.exists():
        refresh(app_root)
    return path.read_text(encoding="utf-8")
