"""Catálogo de herramientas MCP de uxyngraphar (fuente única).

Capas: lectura · consulta_nucleo · escritura.
La escritura nunca es autónoma: exige UXYNGRAPHAR_HUMANO=1 o confirmado_por_persona + frase_confirmacion.
"""

from __future__ import annotations

from .mcp_tools_core import (
    HERRAMIENTAS, MAX_BUSCAR, MAX_TEXTO, _POR_NOMBRE, _tool, herramientas_para_list, raiz_proyecto,
)
from .mcp_tools_read import (
    _alertas, _buscar_sistemas, _diagnostico, _estado_proyecto, _flujo, _guia_mcp, _leer_indice,
    _leer_pieza, _leer_sistema, _listar_piezas_sistema, _memorias_vigentes, _permisos_del_sistema,
    _sistemas_del_proyecto, _verificar_integridad,
)
from .mcp_tools_write import (
    _actualizar_sistema, _cambiar_flujo, _instalar_sistema, _marcar_alertas_vistas, _quitar_sistema,
    _regenerar_indice, _reparar_proyecto,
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
    "instalar_sistema": _instalar_sistema,
    "actualizar_sistema": _actualizar_sistema,
    "quitar_sistema": _quitar_sistema,
    "reparar_proyecto": _reparar_proyecto,
    "cambiar_flujo": _cambiar_flujo,
    "regenerar_indice": _regenerar_indice,
    "marcar_alertas_vistas": _marcar_alertas_vistas,
}


def llamar(nombre: str, argumentos: dict | None = None) -> str:
    """Despacha una herramienta por nombre (EN canónico o alias ES). ValueError/OSError → isError en el transporte."""
    import mcp_aliases
    resolved = mcp_aliases.resolve_tool_name(nombre)
    fn = _HANDLERS.get(resolved)
    if not fn:
        raise ValueError(f"Herramienta desconocida: {nombre}")
    return fn(mcp_aliases.normalize_arguments(argumentos or {}))


PROMPTS_MCP = [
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


def prompts_para_list() -> list[dict]:
    import env_aliases
    if env_aliases.env_bool("UXYNGRAPHAR_MCP_LEGACY_TOOLS"):
        return [*PROMPTS_MCP, *_PROMPTS_LEGACY]
    return list(PROMPTS_MCP)


def texto_prompt(nombre: str, argumentos: dict | None = None) -> str:
    import mcp_aliases
    resolved = mcp_aliases.resolve_prompt_name(nombre)
    argumentos = argumentos or {}
    if resolved == "conectar_proyecto":
        import conexiones
        return conexiones.texto_conectar(
            str(argumentos.get("agent") or argumentos.get("agente") or "cursor"),
            str(argumentos.get("project") or argumentos.get("proyecto") or ""),
        ).get("prompt") or ""
    if resolved == "revisar_integridad":
        return (
            "Review this project's governance with uxyngraphar MCP:\n"
            "1) Call project_status and diagnostics.\n"
            "2) If any system is altered, call verify_integrity and alert the human.\n"
            "3) Never edit systems manually; restore via repair_project after confirmation.\n"
            "4) Read flow and read_index before editing code.\n"
        )
    raise ValueError(f"Prompt desconocido: {nombre}")
