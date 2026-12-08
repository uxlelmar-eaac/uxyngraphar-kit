"""Core MCP tool definitions, schema generation, and path/confirmation helpers."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

import specification as spec
import core

base = spec.base
MAX_TEXT = 60_000
MAX_SEARCH = 30
CORE_READS = ("readme.uxyn.md", "sistema.uxyn.md", "limites.uxyn.md", "permisos.uxyn.md", "memorias.uxyn.md")
PIECE_EXTENSIONS = {".md", ".json", ".txt", ".uxyn.md"}
_ID_OK = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def _tool(
    name: str,
    description: str,
    layer: str,
    properties: dict | None = None,
    required: list[str] | None = None,
) -> dict:
    props = dict(properties or {})
    req = list(required or [])
    if layer in ("write", "escritura"):
        props.setdefault("confirmed_by_human", {
            "type": "boolean",
            "description": "true only if the human approved confirmation_phrase in this chat",
        })
        props.setdefault("confirmation_phrase", {
            "type": "string",
            "description": "Must match the prior attempt phrase (e.g. INSTALL id)",
        })
    schema: dict = {"type": "object", "properties": props}
    if req:
        schema["required"] = req
    return {
        "name": name,
        "description": f"[{layer}] {description}",
        "inputSchema": schema,
        "annotations": {"layer": layer, "capa": {"read":"lectura","write":"escritura","core_query":"consulta_nucleo"}.get(layer, layer)},
        "_capa": {"read":"lectura","write":"escritura","core_query":"consulta_nucleo"}.get(layer, layer), "_layer": layer,
    }


TOOLS: list[dict] = [
    _tool("search_systems", "Busca sistemas en el cat\u00e1logo remoto por el problema que resuelven.",
          "read",
          {"text": {"type": "string", "description": "Qu\u00e9 problema quieres resolver"},
           "limit": {"type": "integer", "description": f"M\u00e1ximo de resultados (1\u2013{MAX_SEARCH}, defecto 15)"}},
          ["text"]),
    _tool("project_systems",
          "Sistemas instalados en este proyecto: activaci\u00f3n, familia, motor, integridad y recibo.",
          "read"),
    _tool("verify_integrity",
          "Comprueba integridad y recibo externo. isError si hay alteraci\u00f3n.",
          "consulta_nucleo",
          {"id": {"type": "string", "description": "Id del sistema; vac\u00edo = todos"}}),
    _tool("read_system",
          "Lee piezas de un sistema instalado solo si est\u00e1 \u00edntegro. Por defecto el n\u00facleo; opcional piezas[].",
          "read",
          {"id": {"type": "string"},
           "pieces": {"type": "array", "items": {"type": "string"},
                      "description": "Rutas relativas (p. ej. readme.uxyn.md, skills/x/SKILL.md)"}},
          ["id"]),
    _tool("flow",
          "Flujo activo (.uxyngraphar/flujo.uxyn.json) y presets del proyecto; aviso si cambi\u00f3 fuera del motor.",
          "read"),
    _tool("system_permissions",
          "Permisos del manifiesto y permisos.uxyn.md de un sistema \u00edntegro.",
          "read", {"id": {"type": "string"}}, ["id"]),
    _tool("project_status",
          "Motor, integridad, flujo, protecciones y avisos compactos de este proyecto.",
          "consulta_nucleo"),
    _tool("alerts",
          "Alertas locales (integridad, flujo, protecciones). Por defecto solo no vistas.",
          "consulta_nucleo",
          {"limit": {"type": "integer", "description": "M\u00e1ximo (1\u2013100, defecto 30)"},
           "unseen_only": {"type": "boolean", "description": "Por defecto true"}}),
    _tool("read_index", "Contenido de .uxyngraphar/indice.uxyn.md.", "read"),
    _tool("list_system_pieces",
          "\u00c1rbol de archivos legibles de un sistema \u00edntegro (md/json bajo el sistema).",
          "read", {"id": {"type": "string"}}, ["id"]),
    _tool("read_piece",
          "Lee un archivo relativo de un sistema \u00edntegro (sin path escape; solo texto).",
          "read",
          {"id": {"type": "string"}, "path": {"type": "string", "description": "Ruta relativa dentro del sistema"}},
          ["id", "ruta"]),
    _tool("active_memories",
          "Memorias del proyecto (.uxyngraphar/trabajo/*/memorias/), solo lectura.",
          "read",
          {"id": {"type": "string", "description": "Filtrar por sistema; vac\u00edo = todos"}}),
    _tool("diagnostics",
          "Avisos del diagn\u00f3stico del motor para este proyecto (integridad, flujo, protecciones\u2026).",
          "consulta_nucleo"),
    _tool("mcp_guide",
          "Gu\u00eda corta: qu\u00e9 herramienta MCP usar y cu\u00e1ndo; reglas de escritura confirmada.",
          "read"),
    _tool("route_act",
          "N\u00facleo motor: enruta un acto can\u00f3nico a planificador/instrucciones/herramientas o sistemas instalados.",
          "read",
          {"act": {"type": "string", "description": "Acto can\u00f3nico (planificar, crear, continuar-plan, \u2026)"}},
          ["act"]),
    _tool("classify_request",
          "N\u00facleo motor: clasifica un pedido en lenguaje natural y enruta (o pide clarificaci\u00f3n PRE).",
          "read",
          {"text": {"type": "string", "description": "Pedido en lenguaje natural"},
           "force": {"type": "boolean", "description": "Si true, ignora PRE abiertas"}},
          ["text"]),
    _tool("link_map",
          "N\u00facleo motor: mapa de v\u00ednculos del proyecto; con escribir=true regenera MAPA-DE-VINCULOS.md.",
          "read",
          {"write": {"type": "boolean", "description": "Si true, escribe .uxyngraphar/proceso/MAPA-DE-VINCULOS.md"}}),
    _tool("list_plans",
          "N\u00facleo motor: lista planes PLN-* en .uxyngraphar/proceso/planes/.",
          "read"),
    _tool("plan_status",
          "N\u00facleo motor: estado y paso_actual de un plan PLN-*.",
          "read",
          {"id": {"type": "string", "description": "Id del plan (PLN-\u2026)"}},
          ["id"]),
    _tool("next_plan_step",
          "N\u00facleo motor: paquete m\u00ednimo de handoff del paso_actual.",
          "read",
          {"id": {"type": "string", "description": "Id del plan (PLN-\u2026)"}},
          ["id"]),
    _tool("approve_plan",
          "N\u00facleo motor: aprueba un plan PLN-* (requiere confirmaci\u00f3n humana).",
          "write",
          {"id": {"type": "string", "description": "Id del plan (PLN-\u2026)"}},
          ["id"]),
    _tool("advance_plan",
          "N\u00facleo motor: avanza paso_actual tras verificar el paso activo.",
          "write",
          {"id": {"type": "string", "description": "Id del plan (PLN-\u2026)"}},
          ["id"]),
    _tool("list_instructions",
          "N\u00facleo motor: lista instrucciones INS-*.",
          "read"),
    _tool("instruction_status",
          "N\u00facleo motor: estado y contexto de una INS-*.",
          "read",
          {"id": {"type": "string", "description": "Id de la instrucci\u00f3n (INS-\u2026)"}},
          ["id"]),
    _tool("approve_instruction",
          "N\u00facleo motor: aprueba una INS-* (requiere confirmaci\u00f3n humana).",
          "write",
          {"id": {"type": "string", "description": "Id de la instrucci\u00f3n (INS-\u2026)"}},
          ["id"]),
    _tool("list_questions",
          "N\u00facleo motor: lista preguntas PRE-*.",
          "read",
          {"open_only": {"type": "boolean", "description": "Si true, solo abiertas"}}),
    _tool("resolve_question",
          "N\u00facleo motor: resuelve una PRE-* (requiere confirmaci\u00f3n humana).",
          "write",
          {"id": {"type": "string", "description": "Id PRE-\u2026"},
           "answer": {"type": "string", "description": "Respuesta de la persona"}},
          ["id"]),
    _tool("list_pending",
          "N\u00facleo motor: bandeja humana agregada (PENDIENTES.md).",
          "read"),
    _tool("verify_close",
          "N\u00facleo motor: verifica cierre de turno (R-16) y regenera ESTADO/PENDIENTES.",
          "read"),
    _tool("session_state",
          "N\u00facleo motor: snapshot de ESTADO.md; con escribir=true lo regenera.",
          "read",
          {"write": {"type": "boolean", "description": "Si true, regenera ESTADO.md"}}),
    _tool("list_authorized_tools",
          "N\u00facleo motor: lista HER vigentes y PRO propuestas.",
          "read"),
    _tool("list_areas",
          "N\u00facleo motor: mapa m\u00ednimo ARE-*.",
          "read"),
    _tool("install_system",
          "Instala uno o m\u00e1s sistemas en el proyecto (desde cach\u00e9/cat\u00e1logo). Requiere confirmaci\u00f3n.",
          "write",
          {"ids": {"type": "array", "items": {"type": "string"}, "description": "Ids a instalar"},
           "base": {"type": "string", "description": "Opcional: sistema base (trabajar_con)"}},
          ["ids"]),
    _tool("update_system",
          "Actualiza sistemas instalados a la versi\u00f3n del cat\u00e1logo/cach\u00e9. Requiere confirmaci\u00f3n.",
          "write",
          {"ids": {"type": "array", "items": {"type": "string"}, "description": "Ids; vac\u00edo = todos actualizables"},
           "force": {"type": "boolean", "description": "Reinstalar aunque la versi\u00f3n coincida"}}),
    _tool("remove_system",
          "Quita un sistema instalado del proyecto. Destructivo. Requiere confirmaci\u00f3n.",
          "write",
          {"id": {"type": "string"},
           "with_work": {"type": "boolean", "description": "Tambi\u00e9n borrar .uxyngraphar/trabajo/<id>"}},
          ["id"]),
    _tool("repair_project",
          "Repara sistemas del proyecto desde origen verificado (nunca reescribe hashes a mano).",
          "write"),
    _tool("change_flow",
          "Cambia campos seguros del flujo activo (modo, leer_por_defecto, secuencia, trabajar_con).",
          "write",
          {"mode": {"type": "string"},
           "read_by_default": {"type": "array", "items": {"type": "string"}},
           "sequence": {"type": "array", "items": {"type": "string"}},
           "work_with": {"type": "string", "description": "Id o '-' para quitar"}}),
    _tool("regenerate_index",
          "Regenera indice.uxyn.md, bloque de agentes y protecciones del proyecto.",
          "write"),
    _tool("mark_alerts_seen",
          "Marca las alertas locales como vistas (no repara la causa).",
          "write"),
]

_BY_NAME = {t["name"]: t for t in TOOLS}


def tools_for_list() -> list[dict]:
    """Return MCP tools/list schemas: canonical English (+ ES aliases if legacy flag set)."""
    import env_aliases
    import mcp_aliases

    out = [mcp_aliases.tool_schema_to_en(t) for t in TOOLS]
    if env_aliases.env_bool("UXYNGRAPHAR_MCP_LEGACY_TOOLS"):
        for tool in TOOLS:
            es_name = mcp_aliases.TOOL_EN_TO_ES.get(tool["name"])
            if not es_name or es_name == tool["name"]:
                continue
            item = mcp_aliases.tool_schema_to_en(tool)
            item = dict(item)
            item["name"] = es_name
            # expose ES arg keys in legacy listing
            schema = dict(item.get("inputSchema") or {})
            props = {
                mcp_aliases.ARG_EN_TO_ES.get(k, k): v
                for k, v in (schema.get("properties") or {}).items()
            }
            req = [mcp_aliases.ARG_EN_TO_ES.get(r, r) for r in (schema.get("required") or [])]
            schema["properties"] = props
            if req:
                schema["required"] = req
            item["inputSchema"] = schema
            out.append(item)
    return out


def _is_kit_home_marker(marker: Path) -> bool:
    """True if this `.uxyngraphar` dir is (or was) the machine kit home, not a project."""
    try:
        import kit_home

        if marker.resolve() == kit_home.carpeta().resolve():
            return True
    except (OSError, ValueError, ImportError):
        pass
    return any((marker / name).exists() for name in ("versiones", "actual", "casa.json", "instalacion.json"))


def project_root(start: Path | None = None) -> Path | None:
    """Walk upward from `start` (or UXYNGRAPHAR_PROJECT / cwd) to find project `.uxyngraphar/`.

    Skips the machine kit home (`~/.uxyngraphar-local`, or a legacy `~/.uxyngraphar`
    that holds versiones/casa.json) so MCP does not treat the user home as a project.
    """
    import env_aliases

    current = (start or Path(env_aliases.env_get("UXYNGRAPHAR_PROJECT") or os.getcwd())).resolve()
    for folder in (current, *current.parents):
        marker = folder / base.CARPETA_RAIZ
        if marker.is_dir() and not _is_kit_home_marker(marker):
            return folder
    return None


def _require_project() -> Path:
    root = project_root()
    if not root:
        raise ValueError("Esta carpeta no tiene uxyngraphar: la persona puede instalar sistemas desde el panel o Conectar.")
    return root


def _to_json(data) -> str:
    return json.dumps(data, ensure_ascii=False, indent=1)


def _require_intact(root: Path, system_id: str) -> dict:
    report = core.comprobar(root, system_id, alertar=True)
    sys_info = (report["sistemas"] or [{}])[0]
    if not sys_info.get("integro"):
        raise ValueError(core.mensaje_sistema_alterado(system_id))
    return sys_info


def _system_folder(root: Path, system_id: str) -> Path:
    if not system_id or not _ID_OK.match(system_id):
        raise ValueError(f"Id de sistema no v\u00e1lido: \u00ab{system_id}\u00bb")
    folder = root / base.CARPETA_SISTEMAS_DE_GOBERNANZA / system_id
    if not (folder / base.MANIFIESTO).is_file():
        raise ValueError(f"No hay un sistema \u00ab{system_id}\u00bb instalado en este proyecto.")
    return folder


def _require_human_ok(args: dict, expected_phrase: str) -> None:
    if os.environ.get(base.VARIABLE_HUMANO, "").strip() in ("1", "true", "s\u00ed", "si", "yes"):
        return
    if args.get("confirmed_by_human") is True and str(args.get("confirmation_phrase") or "").strip() == expected_phrase:
        return
    raise ValueError(_to_json({
        "requiere_confirmacion": True,
        "frase": expected_phrase,
        "efecto": "La persona debe aprobar esta frase en el chat; luego rellama con "
                  "confirmed_by_human=true y confirmation_phrase igual a \u00abfrase\u00bb. "
                  "Tambi\u00e9n vale UXYNGRAPHAR_HUMANO=1 en el proceso del MCP.",
        "como": {"confirmed_by_human": True, "confirmation_phrase": expected_phrase},
    }))


def _ext_ok(path: Path) -> bool:
    name = path.name.lower()
    if name.endswith(".uxyn.md") or name.endswith(".uxyn.json"):
        return True
    return path.suffix.lower() in {".md", ".json", ".txt"}


def _resolve_piece(folder: Path, rel: str) -> Path:
    rel = str(rel or "").replace("\\", "/").strip().lstrip("/")
    if not rel or ".." in rel.split("/") or rel.startswith(".") or "/." in f"/{rel}":
        raise ValueError(f"Ruta de pieza no permitida: \u00ab{rel}\u00bb")
    target = (folder / rel).resolve()
    try:
        target.relative_to(folder.resolve())
    except ValueError:
        raise ValueError(f"Ruta fuera del sistema: \u00ab{rel}\u00bb") from None
    if not target.is_file():
        raise ValueError(f"No existe el archivo \u00ab{rel}\u00bb en el sistema.")
    if not _ext_ok(target):
        raise ValueError(f"Tipo de archivo no legible por MCP: \u00ab{rel}\u00bb")
    return target


# 1.x compatibility aliases
MAX_TEXTO, MAX_BUSCAR, LECTURAS_NUCLEO, EXTENSIONES_PIEZA = MAX_TEXT, MAX_SEARCH, CORE_READS, PIECE_EXTENSIONS
HERRAMIENTAS, _POR_NOMBRE, herramientas_para_list = TOOLS, _BY_NAME, tools_for_list
raiz_proyecto, _proyecto, _json, _exigir_integro = project_root, _require_project, _to_json, _require_intact
_carpeta_sistema, _humano_ok, _resolver_pieza = _system_folder, _require_human_ok, _resolve_piece
