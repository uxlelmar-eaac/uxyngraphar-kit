"""Human-confirmed write handlers for the MCP server."""
from __future__ import annotations

import especificacion as spec
import generar as generate
import nucleo as core
import repo

from .mcp_tools_core import _humano_ok, _json, _proyecto, base


def _install_system(args: dict) -> str:
    root = _proyecto()
    ids = [str(x).strip() for x in (args.get("ids") or []) if str(x).strip()]
    if not ids:
        raise ValueError("Indica ids: lista de sistemas a instalar.")
    _humano_ok(args, "INSTALAR " + ",".join(ids))
    base_id = str(args.get("base") or "").strip() or None
    installed = repo.instalar(root, ids, sistema_base=base_id)
    return _json({"instalados": installed, "proyecto": str(root)})


def _update_system(args: dict) -> str:
    root = _proyecto()
    raw_ids = args.get("ids")
    ids = [str(x).strip() for x in (raw_ids or []) if str(x).strip()] if isinstance(raw_ids, list) else None
    force = bool(args.get("forzar"))
    phrase = "ACTUALIZAR " + (",".join(ids) if ids else "TODOS") + (";FORZAR" if force else "")
    _humano_ok(args, phrase)
    done = repo.actualizar(root, ids, forzar=force)
    return _json({"actualizados": done, "proyecto": str(root)})


def _remove_system(args: dict) -> str:
    root = _proyecto()
    system_id = str(args.get("id") or "").strip()
    if not system_id:
        raise ValueError("Indica id del sistema a quitar.")
    with_work = bool(args.get("con_trabajo"))
    _humano_ok(args, f"QUITAR {system_id}" + (";TRABAJO" if with_work else ""))
    repo.quitar(root, system_id, con_trabajo=with_work)
    return _json({"quitado": system_id, "con_trabajo": with_work, "proyecto": str(root)})


def _repair_project(args: dict) -> str:
    root = _proyecto()
    _humano_ok(args, "REPARAR")
    done = repo.reparar(root)
    return _json({"reparados": done, "proyecto": str(root)})


def _change_flow(args: dict) -> str:
    root = _proyecto()
    generate.flujo_inicial(root)
    current = generate.leer_flujo(root)
    changes: dict = {}
    if args.get("modo") is not None:
        changes["modo"] = str(args.get("modo") or "").strip()
    if args.get("leer_por_defecto") is not None:
        changes["leer_por_defecto"] = list(args.get("leer_por_defecto") or [])
    if args.get("secuencia") is not None:
        changes["secuencia"] = list(args.get("secuencia") or [])
    if "trabajar_con" in args:
        tw = args.get("trabajar_con")
        changes["trabajar_con"] = None if tw in ("-", "", None) else str(tw)
    if not changes:
        raise ValueError("Indica al menos un campo: modo, leer_por_defecto, secuencia o trabajar_con.")
    _humano_ok(args, "CAMBIAR_FLUJO " + ",".join(sorted(changes)))
    updated = {**{k: v for k, v in current.items() if k != "preset"}, **changes}
    errors = generate.guardar_flujo(root, updated)
    if errors:
        raise ValueError("flujo.uxyn.json no cambi\u00f3:\n  " + "\n  ".join(errors))
    return _json({"flujo": generate.leer_flujo(root), "proyecto": str(root)})


def _regenerate_index(args: dict) -> str:
    root = _proyecto()
    _humano_ok(args, "REGENERAR_INDICE")
    generate.regenerar(root)
    return _json({"ok": True, "indice": str(root / base.CARPETA_RAIZ / spec.INDICE), "proyecto": str(root)})


def _mark_alerts_seen(args: dict) -> str:
    _humano_ok(args, "MARCAR_ALERTAS")
    core.marcar_alertas_vistas()
    return _json({"ok": True, "mensaje": "Alertas marcadas como vistas."})


# 1.x compatibility aliases
_instalar_sistema, _actualizar_sistema, _quitar_sistema = _install_system, _update_system, _remove_system
_reparar_proyecto, _cambiar_flujo = _repair_project, _change_flow
_regenerar_indice, _marcar_alertas_vistas = _regenerate_index, _mark_alerts_seen
