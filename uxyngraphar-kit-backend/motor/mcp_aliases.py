"""Canonical English MCP tool, prompt, argument, and confirmation-phrase mappings with Spanish 1.x aliases."""

from __future__ import annotations

TOOL_EN_TO_ES: dict[str, str] = {
    "search_systems": "buscar_sistemas",
    "project_systems": "sistemas_del_proyecto",
    "verify_integrity": "verificar_integridad",
    "read_system": "leer_sistema",
    "flow": "flujo",
    "system_permissions": "permisos_del_sistema",
    "project_status": "estado_proyecto",
    "alerts": "alertas",
    "read_index": "leer_indice",
    "list_system_pieces": "listar_piezas_sistema",
    "read_piece": "leer_pieza",
    "active_memories": "memorias_vigentes",
    "diagnostics": "diagnostico",
    "mcp_guide": "guia_mcp",
    "install_system": "instalar_sistema",
    "update_system": "actualizar_sistema",
    "remove_system": "quitar_sistema",
    "repair_project": "reparar_proyecto",
    "change_flow": "cambiar_flujo",
    "regenerate_index": "regenerar_indice",
    "mark_alerts_seen": "marcar_alertas_vistas",
    "route_act": "enrutar_acto",
    "classify_request": "clasificar_pedido",
    "link_map": "mapa_vinculos",
    "list_plans": "listar_planes",
    "plan_status": "estado_plan",
    "next_plan_step": "siguiente_paso_plan",
    "approve_plan": "aprobar_plan",
    "advance_plan": "avanzar_plan",
    "list_instructions": "listar_instrucciones",
    "instruction_status": "estado_instruccion",
    "approve_instruction": "aprobar_instruccion",
    "list_questions": "listar_preguntas",
    "resolve_question": "resolver_pregunta",
    "list_pending": "listar_pendientes",
    "verify_close": "verificar_cierre",
    "session_state": "estado_sesion",
    "list_authorized_tools": "listar_herramientas_autorizadas",
    "list_areas": "listar_areas",
}

TOOL_ES_TO_EN: dict[str, str] = {v: k for k, v in TOOL_EN_TO_ES.items()}

PROMPT_EN_TO_ES: dict[str, str] = {
    "connect_project": "conectar_proyecto",
    "review_integrity": "revisar_integridad",
}

PROMPT_ES_TO_EN: dict[str, str] = {v: k for k, v in PROMPT_EN_TO_ES.items()}

ARG_EN_TO_ES: dict[str, str] = {
    "text": "texto",
    "limit": "limite",
    "pieces": "piezas",
    "path": "ruta",
    "unseen_only": "solo_no_vistas",
    "force": "forzar",
    "with_work": "con_trabajo",
    "read_by_default": "leer_por_defecto",
    "work_with": "trabajar_con",
    "sequence": "secuencia",
    "mode": "modo",
    "confirmed_by_human": "confirmado_por_persona",
    "confirmation_phrase": "frase_confirmacion",
    "act": "acto",
    "write": "escribir",
    "reason": "motivo",
    "force": "forzar",
    "answer": "respuesta",
    "open_only": "abiertas",
}

ARG_ES_TO_EN: dict[str, str] = {v: k for k, v in ARG_EN_TO_ES.items()}

LAYER_ES_TO_EN: dict[str, str] = {
    "lectura": "read",
    "consulta_nucleo": "core_query",
    "escritura": "write",
}

PHRASE_PREFIX_EN_TO_ES: dict[str, str] = {
    "INSTALL ": "INSTALAR ",
    "UPDATE ": "ACTUALIZAR ",
    "REMOVE ": "QUITAR ",
    "REPAIR": "REPARAR",
    "CHANGE_FLOW ": "CAMBIAR_FLUJO ",
    "REGENERATE_INDEX": "REGENERAR_INDICE",
    "MARK_ALERTS": "MARCAR_ALERTAS",
    "APPROVE_PLAN ": "APROBAR_PLAN ",
    "APPROVE_INS ": "APROBAR_INS ",
    "RESOLVE_PRE ": "RESOLVER_PRE ",
}


def resolve_tool_name(name: str) -> str:
    """Map EN or ES tool name to canonical English registry name."""
    if name in TOOL_EN_TO_ES:
        return name
    return TOOL_ES_TO_EN.get(name, name)


def resolve_prompt_name(name: str) -> str:
    if name in PROMPT_EN_TO_ES:
        return name
    return PROMPT_ES_TO_EN.get(name, name)


PHRASE_PREFIX_ES_TO_EN: dict[str, str] = {v: k for k, v in PHRASE_PREFIX_EN_TO_ES.items()}


def normalize_confirmation_phrase(phrase: str) -> str:
    """Normalize EN or ES confirmation phrase to canonical English internal form."""
    text = phrase.strip()
    # Already EN?
    for en_pref in PHRASE_PREFIX_EN_TO_ES:
        if text.startswith(en_pref):
            return text
    for es_pref, en_pref in PHRASE_PREFIX_ES_TO_EN.items():
        if text.startswith(es_pref):
            rest = text[len(es_pref):]
            rest = rest.replace("TODOS", "ALL").replace(";FORZAR", ";FORCE").replace(";TRABAJO", ";WORK")
            if en_pref == "CHANGE_FLOW ":
                fields = [ARG_ES_TO_EN.get(f.strip(), f.strip()) for f in rest.split(",") if f.strip()]
                rest = ",".join(sorted(fields))
            return en_pref + rest
    return text


def normalize_arguments(args: dict | None) -> dict:
    """Translate ES (or EN) MCP argument keys to canonical English keys."""
    if not isinstance(args, dict):
        return {}
    out: dict = {}
    for k, v in args.items():
        key = ARG_ES_TO_EN.get(k, k)
        if key not in ARG_EN_TO_ES and k in ARG_EN_TO_ES:
            key = k
        value = v
        if key == "confirmation_phrase" and isinstance(value, str):
            value = normalize_confirmation_phrase(value)
        out[key] = value
    return out


LAYER_EN_TO_ES: dict[str, str] = {v: k for k, v in LAYER_ES_TO_EN.items()}


def tool_schema_to_en(tool: dict) -> dict:
    """Ensure tool descriptor is in canonical English (identity if already EN)."""
    en_name = resolve_tool_name(tool["name"])
    schema = dict(tool.get("inputSchema") or {})
    props = schema.get("properties") or {}
    en_props = {}
    for k, v in props.items():
        en_props[ARG_ES_TO_EN.get(k, k) if k not in ARG_EN_TO_ES else k] = v
    en_req = []
    for r in (schema.get("required") or []):
        en_req.append(ARG_ES_TO_EN.get(r, r) if r not in ARG_EN_TO_ES else r)
    new_schema: dict = {"type": "object", "properties": en_props}
    if en_req:
        new_schema["required"] = en_req
    layer = tool.get("_capa") or (tool.get("annotations") or {}).get("capa") or tool.get("annotations", {}).get("layer") or "read"
    layer_en = LAYER_ES_TO_EN.get(layer, layer)
    layer_es = LAYER_EN_TO_ES.get(layer_en, layer if layer in LAYER_ES_TO_EN else "lectura")
    return {
        "name": en_name,
        "description": tool.get("description", ""),
        "inputSchema": new_schema,
        "annotations": {"layer": layer_en, "capa": layer_es},
    }
