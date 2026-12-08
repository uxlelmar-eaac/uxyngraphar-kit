"""MCP tools and prompts catalog (single source of truth).

Layers: read, core_query, and human-confirmed write.
"""
from __future__ import annotations

from .mcp_tools_core import (
    HERRAMIENTAS, MAX_BUSCAR, MAX_TEXTO, _POR_NOMBRE, _tool, herramientas_para_list, raiz_proyecto,  # noqa: F401
)
from .mcp_tools_read import (
    _alertas, _buscar_sistemas, _diagnostico, _estado_proyecto, _flujo, _guia_mcp, _leer_indice,
    _leer_pieza, _leer_sistema, _listar_piezas_sistema, _memorias_vigentes, _permisos_del_sistema,
    _sistemas_del_proyecto, _verificar_integridad,
)
from .mcp_tools_write import (
    _change_flow, _install_system, _mark_alerts_seen, _regenerate_index, _remove_system,
    _repair_project, _update_system,
)
from .mcp_tools_process import (
    _advance_plan, _approve_instruction, _approve_plan, _classify_request, _instruction_status,
    _link_map, _list_areas, _list_authorized_tools, _list_instructions, _list_pending,
    _list_plans, _list_questions, _next_plan_step, _plan_status, _resolve_question,
    _route_act, _session_state, _verify_close,
)

_HANDLERS = {
    "search_systems": _buscar_sistemas,
    "project_systems": _sistemas_del_proyecto,
    "verify_integrity": _verificar_integridad,
    "read_system": _leer_sistema,
    "flow": _flujo,
    "system_permissions": _permisos_del_sistema,
    "project_status": _estado_proyecto,
    "alerts": _alertas,
    "read_index": _leer_indice,
    "list_system_pieces": _listar_piezas_sistema,
    "read_piece": _leer_pieza,
    "active_memories": _memorias_vigentes,
    "diagnostics": _diagnostico,
    "mcp_guide": _guia_mcp,
    "route_act": _route_act,
    "classify_request": _classify_request,
    "link_map": _link_map,
    "list_plans": _list_plans,
    "plan_status": _plan_status,
    "next_plan_step": _next_plan_step,
    "approve_plan": _approve_plan,
    "advance_plan": _advance_plan,
    "list_instructions": _list_instructions,
    "instruction_status": _instruction_status,
    "approve_instruction": _approve_instruction,
    "list_questions": _list_questions,
    "resolve_question": _resolve_question,
    "list_pending": _list_pending,
    "verify_close": _verify_close,
    "session_state": _session_state,
    "list_authorized_tools": _list_authorized_tools,
    "list_areas": _list_areas,
    "install_system": _install_system,
    "update_system": _update_system,
    "remove_system": _remove_system,
    "repair_project": _repair_project,
    "change_flow": _change_flow,
    "regenerate_index": _regenerate_index,
    "mark_alerts_seen": _mark_alerts_seen,
}


def call_tool(name: str, arguments: dict | None = None) -> str:
    """Dispatch a tool by canonical English name or legacy Spanish alias."""
    import mcp_aliases

    resolved = mcp_aliases.resolve_tool_name(name)
    handler = _HANDLERS.get(resolved)
    if not handler:
        raise ValueError(f"Herramienta desconocida: {name}")
    return handler(mcp_aliases.normalize_arguments(arguments or {}))


MCP_PROMPTS = [
    {
        "name": "connect_project",
        "description": "Steps to connect a local AI agent to uxyngraphar (CLI + MCP).",
        "arguments": [
            {"name": "agent", "description": "cursor|claude|codex|gemini|opencode|copilot|grok", "required": True},
            {"name": "project", "description": "Absolute project path", "required": True},
        ],
    },
    {
        "name": "review_integrity",
        "description": "Protocol to review project governance integrity using MCP tools.",
        "arguments": [],
    },
]

_PROMPTS_LEGACY = [
    {
        "name": "conectar_proyecto",
        "description": "Pasos para conectar el agente local a uxyngraphar (CLI + MCP).",
        "arguments": [
            {"name": "agente", "description": "cursor|claude|codex|gemini|opencode|copilot|grok", "required": True},
            {"name": "proyecto", "description": "Ruta absoluta del proyecto", "required": True},
        ],
    },
    {
        "name": "revisar_integridad",
        "description": "Protocolo para revisar integridad del proyecto con tools MCP.",
        "arguments": [],
    },
]


def list_prompts() -> list[dict]:
    import env_aliases

    if env_aliases.env_bool("UXYNGRAPHAR_MCP_LEGACY_TOOLS"):
        return [*MCP_PROMPTS, *_PROMPTS_LEGACY]
    return list(MCP_PROMPTS)


def render_prompt(name: str, arguments: dict | None = None) -> str:
    import mcp_aliases

    resolved = mcp_aliases.resolve_prompt_name(name)
    arguments = arguments or {}
    if resolved == "connect_project":
        import connections

        return connections.texto_conectar(
            str(arguments.get("agent") or arguments.get("agente") or "cursor"),
            str(arguments.get("project") or arguments.get("proyecto") or ""),
        ).get("prompt") or ""
    if resolved == "review_integrity":
        return (
            "Review this project's governance with uxyngraphar MCP:\n"
            "1) Call project_status and diagnostics.\n"
            "2) If any system is altered, call verify_integrity and alert the human.\n"
            "3) Never edit systems manually; restore via repair_project after confirmation.\n"
            "4) Read flow and read_index before editing code.\n"
        )
    raise ValueError(f"Prompt desconocido: {name}")


# 1.x compatibility aliases
llamar, PROMPTS_MCP, prompts_para_list, texto_prompt = call_tool, MCP_PROMPTS, list_prompts, render_prompt
