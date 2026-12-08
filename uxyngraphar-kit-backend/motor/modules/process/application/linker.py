"""Always-on act linker: route a human request to motor planner or installed systems."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import work_paths as wp

MOTOR_PLANNER = "motor:planner"


def _installed_ids(app_root: Path) -> set[str]:
    try:
        import generate

        return {m["id"] for m in generate.installed_systems(Path(app_root))}
    except Exception:
        systems = Path(app_root) / ".uxyngraphar" / "sistemas-de-gobernanza"
        if not systems.is_dir():
            return set()
        return {p.name for p in systems.iterdir() if p.is_dir() and not p.name.startswith(".")}


def list_acts() -> list[str]:
    return sorted((wp.load_acts_config().get("acts") or {}).keys())


def route(app_root: Path, act: str) -> dict[str, Any]:
    """Return layer-1 destination and layer-2 systems for `act` given installed systems."""
    act = (act or "").strip()
    cfg = wp.load_acts_config()
    acts = cfg.get("acts") or {}
    if act not in acts:
        known = ", ".join(list_acts())
        raise ValueError(f"Acto desconocido: {act}. Actos: {known}")

    installed = _installed_ids(app_root)
    entry = acts[act]
    primary = entry.get("primary")
    kind = entry.get("kind") or "system"
    fallback = entry.get("fallback")
    used_fallback = False
    reason = ""

    destination: dict[str, Any]
    if kind == "exception" or primary is None:
        destination = {"type": "exception", "id": None, "label": "documented-read-only"}
        reason = "consulta de solo lectura; cero ediciones"
    elif kind == "motor" or primary == MOTOR_PLANNER:
        destination = {"type": "motor", "id": "planner", "label": "motor-planner"}
        reason = "núcleo planificador del motor"
    else:
        if primary in installed:
            destination = {"type": "system", "id": primary, "label": primary}
            reason = f"sistema instalado: {primary}"
        else:
            used_fallback = True
            destination, reason = _resolve_fallback(fallback, installed, primary)

    moments = []
    for moment_id in entry.get("moments") or []:
        moment = (cfg.get("moments") or {}).get(moment_id) or {}
        systems = [s for s in (moment.get("systems") or []) if s in installed]
        motor = list(moment.get("motor") or [])
        moments.append({
            "id": moment_id,
            "label": moment.get("label") or moment_id,
            "systems": systems,
            "motor": motor,
            "note": moment.get("note") or "",
        })

    return {
        "acto": act,
        "when": entry.get("when") or "",
        "destino": destination,
        "fallback_usado": used_fallback,
        "motivo": reason,
        "momentos": moments,
        "instalados": sorted(installed),
        "obsoletos_como_sistema": list(cfg.get("obsolete_system_ids") or []),
    }


def _resolve_fallback(fallback: Any, installed: set[str], missing_primary: str) -> tuple[dict, str]:
    if fallback == MOTOR_PLANNER or fallback == "motor:planner":
        return (
            {"type": "motor", "id": "planner", "label": "motor-planner"},
            f"{missing_primary} no instalado; fallback motor planner",
        )
    if isinstance(fallback, str) and fallback in installed:
        return (
            {"type": "system", "id": fallback, "label": fallback},
            f"{missing_primary} no instalado; fallback {fallback}",
        )
    if isinstance(fallback, str) and fallback in (wp.load_acts_config().get("acts") or {}):
        # Act alias fallback (e.g. usar-herramienta → editar)
        nested = (wp.load_acts_config().get("acts") or {}).get(fallback) or {}
        primary = nested.get("primary")
        if nested.get("kind") == "motor" or primary == MOTOR_PLANNER:
            return (
                {"type": "motor", "id": "planner", "label": "motor-planner"},
                f"{missing_primary} no instalado; acto fallback {fallback} → motor planner",
            )
        if primary in installed:
            return (
                {"type": "system", "id": primary, "label": primary},
                f"{missing_primary} no instalado; acto fallback {fallback} → {primary}",
            )
    return (
        {"type": "unrouted", "id": None, "label": "ask-human"},
        f"{missing_primary} no instalado y sin fallback usable; preguntar a la persona",
    )


def build_map(app_root: Path) -> dict[str, Any]:
    """Build the full link map for every act against the current project."""
    routes = [route(app_root, act) for act in list_acts()]
    return {
        "proyecto": str(Path(app_root).resolve()),
        "actos": routes,
        "instalados": sorted(_installed_ids(app_root)),
    }


def render_map_markdown(data: dict[str, Any]) -> str:
    lines = [
        "# Mapa de vínculos (núcleo motor)",
        "",
        f"Proyecto: `{data.get('proyecto', '')}`",
        "",
        "Generado por `uxyngraphar vinculador mapa`. No editar a mano.",
        "",
        "## Instalados",
        "",
    ]
    installed = data.get("instalados") or []
    lines.append(", ".join(f"`{s}`" for s in installed) if installed else "(ninguno)")
    lines += ["", "## Capa 1 — actos", ""]
    lines.append("| Acto | Destino | Motivo |")
    lines.append("|---|---|---|")
    for item in data.get("actos") or []:
        dest = item.get("destino") or {}
        label = dest.get("id") or dest.get("label") or "—"
        kind = dest.get("type") or "?"
        lines.append(
            f"| `{item.get('acto')}` | `{kind}:{label}` | {item.get('motivo', '')} |"
        )
    lines += ["", "## Capa 2 — momentos (sistemas presentes)", ""]
    seen: set[str] = set()
    for item in data.get("actos") or []:
        for moment in item.get("momentos") or []:
            mid = moment.get("id")
            if mid in seen:
                continue
            seen.add(mid)
            systems = ", ".join(f"`{s}`" for s in (moment.get("systems") or [])) or "—"
            motor = ", ".join(f"`motor:{m}`" for m in (moment.get("motor") or [])) or "—"
            lines.append(f"- **{moment.get('label')}** (`{mid}`): {systems}; motor: {motor}")
    lines.append("")
    return "\n".join(lines)


def write_map(app_root: Path) -> Path:
    wp.ensure_layout(app_root)
    data = build_map(app_root)
    path = wp.map_path(app_root)
    path.write_text(render_map_markdown(data), encoding="utf-8")
    return path


# Spanish facade aliases
ruta, mapa, mapa_escribir = route, build_map, write_map
listar_actos = list_acts
