"""Catálogo de herramientas MCP de uxyngraphar (fuente única).

Capas: lectura · consulta_nucleo · escritura.
La escritura nunca es autónoma: exige UXYNGRAPHAR_HUMANO=1 o confirmado_por_persona + frase_confirmacion.
"""

from __future__ import annotations

from .herramientas_mcp_nucleo import (
    HERRAMIENTAS, MAX_BUSCAR, MAX_TEXTO, _POR_NOMBRE, _tool, herramientas_para_list, raiz_proyecto,
)
from .herramientas_mcp_lectura import (
    _alertas, _buscar_sistemas, _diagnostico, _estado_proyecto, _flujo, _guia_mcp, _leer_indice,
    _leer_pieza, _leer_sistema, _listar_piezas_sistema, _memorias_vigentes, _permisos_del_sistema,
    _sistemas_del_proyecto, _verificar_integridad,
)
from .herramientas_mcp_escritura import (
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
    """Despacha una herramienta por nombre. ValueError/OSError → isError en el transporte."""
    fn = _HANDLERS.get(nombre)
    if not fn:
        raise ValueError(f"Herramienta desconocida: {nombre}")
    return fn(argumentos or {})


PROMPTS_MCP = [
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


def texto_prompt(nombre: str, argumentos: dict | None = None) -> str:
    argumentos = argumentos or {}
    if nombre == "conectar_proyecto":
        import conexiones
        return conexiones.texto_conectar(
            str(argumentos.get("agente") or "cursor"),
            str(argumentos.get("proyecto") or ""),
        ).get("prompt") or ""
    if nombre == "revisar_integridad":
        return (
            "Revisa la gobernanza de este proyecto con uxyngraphar MCP:\n"
            "1) Llama estado_proyecto y diagnostico.\n"
            "2) Si hay alterados, verificar_integridad y avisa a la persona.\n"
            "3) No edites sistemas a mano; si hay que restaurar, reparar_proyecto tras su confirmación.\n"
            "4) Lee flujo y leer_indice antes de tocar código.\n"
        )
    raise ValueError(f"Prompt desconocido: {nombre}")
