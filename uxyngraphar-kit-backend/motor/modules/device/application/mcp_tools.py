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
    "buscar_sistemas": _buscar_sistemas,
    "sistemas_del_proyecto": _sistemas_del_proyecto,
    "verificar_integridad": _verificar_integridad,
    "leer_sistema": _leer_sistema,
    "flujo": _flujo,
    "permisos_del_sistema": _permisos_del_sistema,
    "estado_proyecto": _estado_proyecto,
    "alertas": _alertas,
    "leer_indice": _leer_indice,
    "listar_piezas_sistema": _listar_piezas_sistema,
    "leer_pieza": _leer_pieza,
    "memorias_vigentes": _memorias_vigentes,
    "diagnostico": _diagnostico,
    "guia_mcp": _guia_mcp,
    "enrutar_acto": _route_act,
    "clasificar_pedido": _classify_request,
    "mapa_vinculos": _link_map,
    "listar_planes": _list_plans,
    "estado_plan": _plan_status,
    "siguiente_paso_plan": _next_plan_step,
    "aprobar_plan": _approve_plan,
    "avanzar_plan": _advance_plan,
    "listar_instrucciones": _list_instructions,
    "estado_instruccion": _instruction_status,
    "aprobar_instruccion": _approve_instruction,
    "listar_preguntas": _list_questions,
    "resolver_pregunta": _resolve_question,
    "listar_pendientes": _list_pending,
    "verificar_cierre": _verify_close,
    "estado_sesion": _session_state,
    "listar_herramientas_autorizadas": _list_authorized_tools,
    "listar_areas": _list_areas,
    "instalar_sistema": _install_system,
    "actualizar_sistema": _update_system,
    "quitar_sistema": _remove_system,
    "reparar_proyecto": _repair_project,
    "cambiar_flujo": _change_flow,
    "regenerar_indice": _regenerate_index,
    "marcar_alertas_vistas": _mark_alerts_seen,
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
    if resolved == "conectar_proyecto":
        import conexiones

        return conexiones.texto_conectar(
            str(arguments.get("agent") or arguments.get("agente") or "cursor"),
            str(arguments.get("project") or arguments.get("proyecto") or ""),
        ).get("prompt") or ""
    if resolved == "revisar_integridad":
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
