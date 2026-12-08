"""Always-on implementation planner: strict PLN-* plans with paso_actual continuity."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from typing import Any

from . import work_paths as wp

_FRONT = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)
_STEP_HEADER = re.compile(r"^###\s+(\d+\.\d+)\s+", re.MULTILINE)
_FIELD = re.compile(r"^([a-zA-Z0-9_]+):\s*(.*)$", re.MULTILINE)


def _today() -> str:
    return date.today().strftime("%Y%m%d")


def _slugify(text: str) -> str:
    raw = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return raw[:48] or "plan"


def _parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    match = _FRONT.match(text)
    if not match:
        return {}, text
    meta: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip().strip('"').strip("'")
    body = text[match.end():]
    return meta, body


def _dump_frontmatter(meta: dict[str, str], body: str) -> str:
    lines = ["---"]
    for key in (
        "id", "titulo", "estado", "paso_actual", "perfil_ejecutor",
        "creado", "actualizado",
    ):
        if key in meta and meta[key] != "":
            lines.append(f"{key}: {meta[key]}")
    for key, value in meta.items():
        if key in {
            "id", "titulo", "estado", "paso_actual", "perfil_ejecutor",
            "creado", "actualizado",
        }:
            continue
        lines.append(f"{key}: {value}")
    lines.append("---")
    body = body if body.startswith("\n") else "\n" + body
    if not body.endswith("\n"):
        body += "\n"
    return "\n".join(lines) + body


def _find_plan_file(app_root: Path, plan_id: str) -> Path:
    root = wp.plans_root(app_root)
    if not root.is_dir():
        raise FileNotFoundError(f"No hay planes en {root}")
    matches = list(root.rglob(f"{plan_id}.md"))
    if not matches:
        raise FileNotFoundError(f"Plan no encontrado: {plan_id}")
    return matches[0]


def _read_plan(path: Path) -> tuple[dict[str, str], str]:
    return _parse_frontmatter(path.read_text(encoding="utf-8"))


def _write_plan(path: Path, meta: dict[str, str], body: str) -> None:
    meta = dict(meta)
    meta["actualizado"] = date.today().isoformat()
    path.write_text(_dump_frontmatter(meta, body), encoding="utf-8")


def _move_plan(app_root: Path, path: Path, new_status: str) -> Path:
    folder = wp.plans_root(app_root) / wp.state_folder(new_status)
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / path.name
    if dest.resolve() != path.resolve():
        if dest.exists():
            dest.unlink()
        path.replace(dest)
    return dest


def _step_ids(body: str) -> list[str]:
    return _STEP_HEADER.findall(body)


def _template(plan_id: str, title: str, settings: dict) -> str:
    today = date.today().isoformat()
    max_files = settings.get("max_archivos_por_paso", 3)
    return f"""---
id: {plan_id}
titulo: {title}
estado: propuesta
paso_actual: 1.1
perfil_ejecutor: {settings.get("perfil_ejecutor_por_defecto", "modelo-ligero")}
creado: {today}
actualizado: {today}
---

# {title}

## Objetivo

{{{{describir el resultado verificable del plan}}}}

## Invariantes

- {{{{regla que no puede romperse durante la ejecución}}}}

## Anclas verificadas

- `ruta/al/archivo` — {{{{por qué ancla el diseño}}}}

## Pasos

### 1.1 Primer paso atómico

- **Objetivo:** {{{{cambio concreto}}}}
- **Anclas:** `ruta` (máx. {max_files} archivos)
- **Precondiciones:** ninguna o paso previo
- **Criterio binario:** {{{{sí/no observable}}}}
- **Verificación:** `comando exacto`
- **Fuera de alcance del paso:** {{{{qué no tocar}}}}
- **Escalada:** si el código real contradice el plan, volver al planificador

### 1.2 Segundo paso atómico

- **Objetivo:** {{{{…}}}}
- **Anclas:** `ruta`
- **Precondiciones:** 1.1 completo
- **Criterio binario:** {{{{…}}}}
- **Verificación:** `comando`
- **Fuera de alcance del paso:** {{{{…}}}}
- **Escalada:** {{{{…}}}}

## Handoff

- Último paso cerrado: —
- Siguiente paso (`paso_actual`): 1.1
- Estado de pruebas: pendiente
- Bloqueos abiertos: ninguno
"""


def create_plan(app_root: Path, title: str, slug: str | None = None) -> dict[str, Any]:
    wp.ensure_layout(app_root)
    settings = wp.load_settings(app_root)
    slug = _slugify(slug or title)
    plan_id = f"{wp.PLAN_PREFIX}-{_today()}-{slug}"
    folder = wp.plans_root(app_root) / wp.state_folder("propuesta")
    path = folder / f"{plan_id}.md"
    if path.exists():
        raise FileExistsError(f"Ya existe el plan {plan_id}")
    path.write_text(_template(plan_id, title.strip() or plan_id, settings), encoding="utf-8")
    refresh_index(app_root)
    return {"id": plan_id, "ruta": str(path), "estado": "propuesta"}


def approve_plan(app_root: Path, plan_id: str, *, human: bool = False) -> dict[str, Any]:
    if not human:
        raise ValueError("Aprobar un plan requiere --humano (confirmación de la persona).")
    path = _find_plan_file(app_root, plan_id)
    meta, body = _read_plan(path)
    if meta.get("estado") not in {"propuesta", "aprobada"}:
        raise ValueError(f"Solo se aprueban planes en propuesta (ahora: {meta.get('estado')})")
    steps = _step_ids(body)
    if len(steps) < 2:
        raise ValueError("El plan necesita al menos 2 pasos atómicos (### N.M) antes de aprobar.")
    if "{{" in body:
        raise ValueError("Quedan marcadores {{…}} por rellenar; no se puede aprobar.")
    meta["estado"] = "en-curso"
    meta["paso_actual"] = steps[0]
    path = _move_plan(app_root, path, "en-curso")
    _write_plan(path, meta, body)
    refresh_index(app_root)
    return {"id": plan_id, "estado": "en-curso", "paso_actual": meta["paso_actual"], "ruta": str(path)}


def list_plans(app_root: Path) -> list[dict[str, Any]]:
    wp.ensure_layout(app_root)
    out: list[dict[str, Any]] = []
    for path in sorted(wp.plans_root(app_root).rglob("PLN-*.md")):
        meta, _ = _read_plan(path)
        out.append({
            "id": meta.get("id") or path.stem,
            "titulo": meta.get("titulo") or "",
            "estado": meta.get("estado") or "",
            "paso_actual": meta.get("paso_actual") or "",
            "ruta": str(path),
        })
    return out


def plan_status(app_root: Path, plan_id: str) -> dict[str, Any]:
    path = _find_plan_file(app_root, plan_id)
    meta, body = _read_plan(path)
    steps = _step_ids(body)
    current = meta.get("paso_actual") or (steps[0] if steps else "")
    return {
        "id": meta.get("id") or plan_id,
        "titulo": meta.get("titulo") or "",
        "estado": meta.get("estado") or "",
        "paso_actual": current,
        "pasos": steps,
        "ruta": str(path),
        "perfil_ejecutor": meta.get("perfil_ejecutor") or "",
    }


def next_step(app_root: Path, plan_id: str) -> dict[str, Any]:
    """Return the minimal handoff package for the current step."""
    status = plan_status(app_root, plan_id)
    if status["estado"] not in {"aprobada", "en-curso", "bloqueada"}:
        raise ValueError(f"El plan {plan_id} no está en ejecución (estado: {status['estado']})")
    path = Path(status["ruta"])
    _meta, body = _read_plan(path)
    step_id = status["paso_actual"]
    block = _extract_step_block(body, step_id)
    return {
        "id": plan_id,
        "paso_actual": step_id,
        "paquete": block.strip(),
        "perfil_ejecutor": status["perfil_ejecutor"],
        "instruccion": (
            "Ejecuta solo este paso; no improvises fuera de sus anclas. "
            "Si el código real contradice el plan, escala al planificador."
        ),
    }


def _extract_step_block(body: str, step_id: str) -> str:
    pattern = re.compile(
        rf"(###\s+{re.escape(step_id)}\s+.*?)(?=\n###\s+\d+\.\d+\s+|\n##\s+|\Z)",
        re.DOTALL,
    )
    match = pattern.search(body)
    if not match:
        raise ValueError(f"Paso {step_id} no encontrado en el plan")
    return match.group(1)


def advance(app_root: Path, plan_id: str) -> dict[str, Any]:
    path = _find_plan_file(app_root, plan_id)
    meta, body = _read_plan(path)
    if meta.get("estado") not in {"en-curso", "aprobada", "bloqueada"}:
        raise ValueError(f"No se puede avanzar un plan en estado {meta.get('estado')}")
    steps = _step_ids(body)
    current = meta.get("paso_actual") or steps[0]
    if current not in steps:
        raise ValueError(f"paso_actual {current} no está en el plan")
    idx = steps.index(current)
    if idx + 1 >= len(steps):
        meta["estado"] = "hecha"
        meta["paso_actual"] = current
        path = _move_plan(app_root, path, "hecha")
        body = _update_handoff(body, current, "—", "completas")
        _write_plan(path, meta, body)
        refresh_index(app_root)
        return {"id": plan_id, "estado": "hecha", "paso_actual": current, "cerrado": True}
    nxt = steps[idx + 1]
    meta["estado"] = "en-curso"
    meta["paso_actual"] = nxt
    body = _update_handoff(body, current, nxt, "en curso")
    path = _move_plan(app_root, path, "en-curso")
    _write_plan(path, meta, body)
    refresh_index(app_root)
    return {"id": plan_id, "estado": "en-curso", "paso_actual": nxt, "cerrado": False}


def block_plan(app_root: Path, plan_id: str, reason: str) -> dict[str, Any]:
    path = _find_plan_file(app_root, plan_id)
    meta, body = _read_plan(path)
    meta["estado"] = "bloqueada"
    meta["bloqueo"] = (reason or "").strip() or "sin detalle"
    body = _update_handoff(
        body,
        meta.get("paso_actual") or "—",
        meta.get("paso_actual") or "—",
        "bloqueado",
        blockers=meta["bloqueo"],
    )
    path = _move_plan(app_root, path, "bloqueada")
    _write_plan(path, meta, body)
    refresh_index(app_root)
    return {"id": plan_id, "estado": "bloqueada", "bloqueo": meta["bloqueo"], "ruta": str(path)}


def derive_batch(app_root: Path, plan_id: str) -> dict[str, Any]:
    """Produce a batch packet and open a native INS-* in propuesta (motor instructions)."""
    from . import instructions

    packet = next_step(app_root, plan_id)
    ins = instructions.from_plan_batch(
        app_root, plan_id, packet["paso_actual"], packet["paquete"],
    )
    try:
        from . import session_state

        session_state.refresh(app_root)
    except Exception:
        pass
    return {
        **packet,
        "derivar_a": "motor:instructions",
        "ins_id": ins["id"],
        "ins_ruta": ins["ruta"],
        "lote": {
            "plan_id": plan_id,
            "paso": packet["paso_actual"],
            "max_archivos": wp.load_settings(app_root).get("max_archivos_por_lote", 5),
            "texto": packet["paquete"],
            "ins_id": ins["id"],
        },
    }


def close_plan(app_root: Path, plan_id: str) -> dict[str, Any]:
    path = _find_plan_file(app_root, plan_id)
    meta, body = _read_plan(path)
    meta["estado"] = "hecha"
    path = _move_plan(app_root, path, "hecha")
    body = _update_handoff(body, meta.get("paso_actual") or "—", "—", "completas")
    _write_plan(path, meta, body)
    refresh_index(app_root)
    return {"id": plan_id, "estado": "hecha", "ruta": str(path)}


def _update_handoff(
    body: str,
    last_closed: str,
    next_step_id: str,
    tests: str,
    blockers: str = "ninguno",
) -> str:
    block = (
        "## Handoff\n\n"
        f"- Último paso cerrado: {last_closed}\n"
        f"- Siguiente paso (`paso_actual`): {next_step_id}\n"
        f"- Estado de pruebas: {tests}\n"
        f"- Bloqueos abiertos: {blockers}\n"
    )
    if "## Handoff" in body:
        return re.sub(r"## Handoff\n.*", block.rstrip() + "\n", body, count=1, flags=re.DOTALL)
    return body.rstrip() + "\n\n" + block


def refresh_index(app_root: Path) -> Path:
    wp.ensure_layout(app_root)
    plans = list_plans(app_root)
    lines = ["# Planes de implementación", "", "Generado por el núcleo motor (`uxyngraphar plan indice`).", ""]
    if not plans:
        lines.append("(sin planes)")
    else:
        lines += ["| Id | Título | Estado | Paso actual |", "|---|---|---|---|"]
        for item in plans:
            lines.append(
                f"| `{item['id']}` | {item['titulo']} | {item['estado']} | `{item['paso_actual'] or '—'}` |"
            )
    path = wp.plans_index_path(app_root)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


# Spanish aliases
nuevo, aprobar, listar, estado, siguiente, avanzar, bloquear, derivar_lote, cerrar, indice = (
    create_plan, approve_plan, list_plans, plan_status, next_step, advance,
    block_plan, derive_batch, close_plan, refresh_index,
)
