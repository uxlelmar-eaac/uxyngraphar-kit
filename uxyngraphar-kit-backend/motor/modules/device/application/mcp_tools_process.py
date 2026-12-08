"""MCP handlers for the always-on process core (linker + planner)."""

from __future__ import annotations

import vinculador as linker
import planificador as planner

from .mcp_tools_core import _humano_ok, _json, _proyecto


def _route_act(args: dict) -> str:
    act = str(args.get("acto") or "").strip()
    if not act:
        raise ValueError("Indica acto (p. ej. planificar, crear, continuar-plan).")
    return _json(linker.route(_proyecto(), act))


def _link_map(args: dict) -> str:
    root = _proyecto()
    write = bool(args.get("escribir"))
    if write:
        path = linker.write_map(root)
        data = linker.build_map(root)
        data["ruta"] = str(path)
        return _json(data)
    return _json(linker.build_map(root))


def _list_plans(args: dict) -> str:
    return _json(planner.list_plans(_proyecto()))


def _plan_status(args: dict) -> str:
    plan_id = str(args.get("id") or "").strip()
    if not plan_id:
        raise ValueError("Indica id del plan (PLN-…).")
    return _json(planner.plan_status(_proyecto(), plan_id))


def _next_plan_step(args: dict) -> str:
    plan_id = str(args.get("id") or "").strip()
    if not plan_id:
        raise ValueError("Indica id del plan (PLN-…).")
    return _json(planner.next_step(_proyecto(), plan_id))


def _approve_plan(args: dict) -> str:
    plan_id = str(args.get("id") or "").strip()
    if not plan_id:
        raise ValueError("Indica id del plan (PLN-…).")
    _humano_ok(args, f"APROBAR_PLAN {plan_id}")  # EN alias: APPROVE_PLAN <id>
    return _json(planner.approve_plan(_proyecto(), plan_id, human=True))


def _advance_plan(args: dict) -> str:
    plan_id = str(args.get("id") or "").strip()
    if not plan_id:
        raise ValueError("Indica id del plan (PLN-…).")
    return _json(planner.advance(_proyecto(), plan_id))
