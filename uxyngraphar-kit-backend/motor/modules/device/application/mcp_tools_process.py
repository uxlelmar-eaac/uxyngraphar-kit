"""MCP handlers for the always-on process core."""

from __future__ import annotations

import vinculador as linker
import planificador as planner
import instrucciones as instructions
import preguntas as clarify
import estado_sesion as session_state
import verificar_cierre as close_check
import pendientes as inbox
import herramientas_autorizadas as auth_tools
import areas

from .mcp_tools_core import _humano_ok, _json, _proyecto


def _route_act(args: dict) -> str:
    act = str(args.get("acto") or "").strip()
    if not act:
        raise ValueError("Indica acto (p. ej. planificar, crear, continuar-plan).")
    return _json(linker.route(_proyecto(), act))


def _classify_request(args: dict) -> str:
    text = str(args.get("texto") or "").strip()
    if not text:
        raise ValueError("Indica texto del pedido.")
    return _json(linker.classify_and_route(_proyecto(), text, force=bool(args.get("forzar"))))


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


def _list_instructions(args: dict) -> str:
    return _json(instructions.list_instructions(_proyecto()))


def _instruction_status(args: dict) -> str:
    ins_id = str(args.get("id") or "").strip()
    if not ins_id:
        raise ValueError("Indica id de la instrucción (INS-…).")
    return _json(instructions.status(_proyecto(), ins_id))


def _approve_instruction(args: dict) -> str:
    ins_id = str(args.get("id") or "").strip()
    if not ins_id:
        raise ValueError("Indica id de la instrucción (INS-…).")
    _humano_ok(args, f"APROBAR_INS {ins_id}")
    return _json(instructions.approve(_proyecto(), ins_id, human=True))


def _list_questions(args: dict) -> str:
    only_open = bool(args.get("abiertas") or args.get("solo_abiertas"))
    return _json(clarify.list_questions(_proyecto(), only_open=only_open))


def _resolve_question(args: dict) -> str:
    pre_id = str(args.get("id") or "").strip()
    if not pre_id:
        raise ValueError("Indica id de la pregunta (PRE-…).")
    _humano_ok(args, f"RESOLVER_PRE {pre_id}")
    return _json(clarify.resolve(
        _proyecto(), pre_id, human=True, answer=str(args.get("respuesta") or ""),
    ))


def _list_pending(args: dict) -> str:
    root = _proyecto()
    inbox.refresh(root)
    return _json(inbox.list_pending(root))


def _verify_close(args: dict) -> str:
    return _json(close_check.verify(_proyecto()))


def _session_state(args: dict) -> str:
    root = _proyecto()
    if args.get("escribir"):
        path = session_state.refresh(root)
        data = session_state.snapshot(root)
        data["ruta"] = str(path)
        return _json(data)
    session_state.read_or_create(root)
    return _json(session_state.snapshot(root))


def _list_authorized_tools(args: dict) -> str:
    return _json(auth_tools.list_tools(_proyecto()))


def _list_areas(args: dict) -> str:
    return _json(areas.list_areas(_proyecto()))
