"""Core MCP tool definitions, schema generation, and path/confirmation helpers."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

import especificacion as spec
import nucleo as core

base = spec.base
MAX_TEXT = 60_000
MAX_SEARCH = 30
CORE_READS = ("readme.uxyn.md", "sistema.uxyn.md", "limites.uxyn.md", "permisos.uxyn.md", "memorias.uxyn.md")
PIECE_EXTENSIONS = {".md", ".json", ".txt", ".uxyn.md"}
_ID_OK = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def _tool(
    name: str,
    description: str,
    capa: str,
    properties: dict | None = None,
    required: list[str] | None = None,
) -> dict:
    props = dict(properties or {})
    req = list(required or [])
    if capa == "escritura":
        props.setdefault("confirmado_por_persona", {
            "type": "boolean",
            "description": "true solo si la persona aprob\u00f3 en este chat la frase_confirmacion",
        })
        props.setdefault("frase_confirmacion", {
            "type": "string",
            "description": "Debe coincidir con la frase del intento previo (p. ej. INSTALAR id)",
        })
    schema: dict = {"type": "object", "properties": props}
    if req:
        schema["required"] = req
    return {
        "name": name,
        "description": f"[{capa}] {description}",
        "inputSchema": schema,
        "annotations": {"capa": capa},
        "_capa": capa,
    }


TOOLS: list[dict] = [
    _tool("buscar_sistemas", "Busca sistemas en el cat\u00e1logo remoto por el problema que resuelven.",
          "lectura",
          {"texto": {"type": "string", "description": "Qu\u00e9 problema quieres resolver"},
           "limite": {"type": "integer", "description": f"M\u00e1ximo de resultados (1\u2013{MAX_SEARCH}, defecto 15)"}},
          ["texto"]),
    _tool("sistemas_del_proyecto",
          "Sistemas instalados en este proyecto: activaci\u00f3n, familia, motor, integridad y recibo.",
          "lectura"),
    _tool("verificar_integridad",
          "Comprueba integridad y recibo externo. isError si hay alteraci\u00f3n.",
          "consulta_nucleo",
          {"id": {"type": "string", "description": "Id del sistema; vac\u00edo = todos"}}),
    _tool("leer_sistema",
          "Lee piezas de un sistema instalado solo si est\u00e1 \u00edntegro. Por defecto el n\u00facleo; opcional piezas[].",
          "lectura",
          {"id": {"type": "string"},
           "piezas": {"type": "array", "items": {"type": "string"},
                      "description": "Rutas relativas (p. ej. readme.uxyn.md, skills/x/SKILL.md)"}},
          ["id"]),
    _tool("flujo",
          "Flujo activo (.uxyngraphar/flujo.uxyn.json) y presets del proyecto; aviso si cambi\u00f3 fuera del motor.",
          "lectura"),
    _tool("permisos_del_sistema",
          "Permisos del manifiesto y permisos.uxyn.md de un sistema \u00edntegro.",
          "lectura", {"id": {"type": "string"}}, ["id"]),
    _tool("estado_proyecto",
          "Motor, integridad, flujo, protecciones y avisos compactos de este proyecto.",
          "consulta_nucleo"),
    _tool("alertas",
          "Alertas locales (integridad, flujo, protecciones). Por defecto solo no vistas.",
          "consulta_nucleo",
          {"limite": {"type": "integer", "description": "M\u00e1ximo (1\u2013100, defecto 30)"},
           "solo_no_vistas": {"type": "boolean", "description": "Por defecto true"}}),
    _tool("leer_indice", "Contenido de .uxyngraphar/indice.uxyn.md.", "lectura"),
    _tool("listar_piezas_sistema",
          "\u00c1rbol de archivos legibles de un sistema \u00edntegro (md/json bajo el sistema).",
          "lectura", {"id": {"type": "string"}}, ["id"]),
    _tool("leer_pieza",
          "Lee un archivo relativo de un sistema \u00edntegro (sin path escape; solo texto).",
          "lectura",
          {"id": {"type": "string"}, "ruta": {"type": "string", "description": "Ruta relativa dentro del sistema"}},
          ["id", "ruta"]),
    _tool("memorias_vigentes",
          "Memorias del proyecto (.uxyngraphar/trabajo/*/memorias/), solo lectura.",
          "lectura",
          {"id": {"type": "string", "description": "Filtrar por sistema; vac\u00edo = todos"}}),
    _tool("diagnostico",
          "Avisos del diagn\u00f3stico del motor para este proyecto (integridad, flujo, protecciones\u2026).",
          "consulta_nucleo"),
    _tool("guia_mcp",
          "Gu\u00eda corta: qu\u00e9 herramienta MCP usar y cu\u00e1ndo; reglas de escritura confirmada.",
          "lectura"),
    _tool("enrutar_acto",
          "N\u00facleo motor: enruta un acto can\u00f3nico a planificador/instrucciones/herramientas o sistemas instalados.",
          "lectura",
          {"acto": {"type": "string", "description": "Acto can\u00f3nico (planificar, crear, continuar-plan, \u2026)"}},
          ["acto"]),
    _tool("clasificar_pedido",
          "N\u00facleo motor: clasifica un pedido en lenguaje natural y enruta (o pide clarificaci\u00f3n PRE).",
          "lectura",
          {"texto": {"type": "string", "description": "Pedido en lenguaje natural"},
           "forzar": {"type": "boolean", "description": "Si true, ignora PRE abiertas"}},
          ["texto"]),
    _tool("mapa_vinculos",
          "N\u00facleo motor: mapa de v\u00ednculos del proyecto; con escribir=true regenera MAPA-DE-VINCULOS.md.",
          "lectura",
          {"escribir": {"type": "boolean", "description": "Si true, escribe .uxyngraphar/proceso/MAPA-DE-VINCULOS.md"}}),
    _tool("listar_planes",
          "N\u00facleo motor: lista planes PLN-* en .uxyngraphar/proceso/planes/.",
          "lectura"),
    _tool("estado_plan",
          "N\u00facleo motor: estado y paso_actual de un plan PLN-*.",
          "lectura",
          {"id": {"type": "string", "description": "Id del plan (PLN-\u2026)"}},
          ["id"]),
    _tool("siguiente_paso_plan",
          "N\u00facleo motor: paquete m\u00ednimo de handoff del paso_actual.",
          "lectura",
          {"id": {"type": "string", "description": "Id del plan (PLN-\u2026)"}},
          ["id"]),
    _tool("aprobar_plan",
          "N\u00facleo motor: aprueba un plan PLN-* (requiere confirmaci\u00f3n humana).",
          "escritura",
          {"id": {"type": "string", "description": "Id del plan (PLN-\u2026)"}},
          ["id"]),
    _tool("avanzar_plan",
          "N\u00facleo motor: avanza paso_actual tras verificar el paso activo.",
          "escritura",
          {"id": {"type": "string", "description": "Id del plan (PLN-\u2026)"}},
          ["id"]),
    _tool("listar_instrucciones",
          "N\u00facleo motor: lista instrucciones INS-*.",
          "lectura"),
    _tool("estado_instruccion",
          "N\u00facleo motor: estado y contexto de una INS-*.",
          "lectura",
          {"id": {"type": "string", "description": "Id de la instrucci\u00f3n (INS-\u2026)"}},
          ["id"]),
    _tool("aprobar_instruccion",
          "N\u00facleo motor: aprueba una INS-* (requiere confirmaci\u00f3n humana).",
          "escritura",
          {"id": {"type": "string", "description": "Id de la instrucci\u00f3n (INS-\u2026)"}},
          ["id"]),
    _tool("listar_preguntas",
          "N\u00facleo motor: lista preguntas PRE-*.",
          "lectura",
          {"abiertas": {"type": "boolean", "description": "Si true, solo abiertas"}}),
    _tool("resolver_pregunta",
          "N\u00facleo motor: resuelve una PRE-* (requiere confirmaci\u00f3n humana).",
          "escritura",
          {"id": {"type": "string", "description": "Id PRE-\u2026"},
           "respuesta": {"type": "string", "description": "Respuesta de la persona"}},
          ["id"]),
    _tool("listar_pendientes",
          "N\u00facleo motor: bandeja humana agregada (PENDIENTES.md).",
          "lectura"),
    _tool("verificar_cierre",
          "N\u00facleo motor: verifica cierre de turno (R-16) y regenera ESTADO/PENDIENTES.",
          "lectura"),
    _tool("estado_sesion",
          "N\u00facleo motor: snapshot de ESTADO.md; con escribir=true lo regenera.",
          "lectura",
          {"escribir": {"type": "boolean", "description": "Si true, regenera ESTADO.md"}}),
    _tool("listar_herramientas_autorizadas",
          "N\u00facleo motor: lista HER vigentes y PRO propuestas.",
          "lectura"),
    _tool("listar_areas",
          "N\u00facleo motor: mapa m\u00ednimo ARE-*.",
          "lectura"),
    _tool("instalar_sistema",
          "Instala uno o m\u00e1s sistemas en el proyecto (desde cach\u00e9/cat\u00e1logo). Requiere confirmaci\u00f3n.",
          "escritura",
          {"ids": {"type": "array", "items": {"type": "string"}, "description": "Ids a instalar"},
           "base": {"type": "string", "description": "Opcional: sistema base (trabajar_con)"}},
          ["ids"]),
    _tool("actualizar_sistema",
          "Actualiza sistemas instalados a la versi\u00f3n del cat\u00e1logo/cach\u00e9. Requiere confirmaci\u00f3n.",
          "escritura",
          {"ids": {"type": "array", "items": {"type": "string"}, "description": "Ids; vac\u00edo = todos actualizables"},
           "forzar": {"type": "boolean", "description": "Reinstalar aunque la versi\u00f3n coincida"}}),
    _tool("quitar_sistema",
          "Quita un sistema instalado del proyecto. Destructivo. Requiere confirmaci\u00f3n.",
          "escritura",
          {"id": {"type": "string"},
           "con_trabajo": {"type": "boolean", "description": "Tambi\u00e9n borrar .uxyngraphar/trabajo/<id>"}},
          ["id"]),
    _tool("reparar_proyecto",
          "Repara sistemas del proyecto desde origen verificado (nunca reescribe hashes a mano).",
          "escritura"),
    _tool("cambiar_flujo",
          "Cambia campos seguros del flujo activo (modo, leer_por_defecto, secuencia, trabajar_con).",
          "escritura",
          {"modo": {"type": "string"},
           "leer_por_defecto": {"type": "array", "items": {"type": "string"}},
           "secuencia": {"type": "array", "items": {"type": "string"}},
           "trabajar_con": {"type": "string", "description": "Id o '-' para quitar"}}),
    _tool("regenerar_indice",
          "Regenera indice.uxyn.md, bloque de agentes y protecciones del proyecto.",
          "escritura"),
    _tool("marcar_alertas_vistas",
          "Marca las alertas locales como vistas (no repara la causa).",
          "escritura"),
]

_BY_NAME = {t["name"]: t for t in TOOLS}


def tools_for_list() -> list[dict]:
    """Return MCP tools/list schemas: canonical English (+ ES aliases if legacy flag set)."""
    import env_aliases
    import mcp_aliases

    out = [mcp_aliases.tool_schema_to_en(t) for t in TOOLS]
    if env_aliases.env_bool("UXYNGRAPHAR_MCP_LEGACY_TOOLS"):
        for tool in TOOLS:
            item = {k: v for k, v in tool.items() if not k.startswith("_")}
            if item["name"] not in {x["name"] for x in out}:
                out.append(item)
    return out


def project_root(start: Path | None = None) -> Path | None:
    """Walk upward from `start` (or UXYNGRAPHAR_PROJECT / cwd) to find `.uxyngraphar/`."""
    import env_aliases

    current = (start or Path(env_aliases.env_get("UXYNGRAPHAR_PROJECT") or os.getcwd())).resolve()
    for folder in (current, *current.parents):
        if (folder / base.CARPETA_RAIZ).is_dir():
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
    if args.get("confirmado_por_persona") is True and str(args.get("frase_confirmacion") or "").strip() == expected_phrase:
        return
    raise ValueError(_to_json({
        "requiere_confirmacion": True,
        "frase": expected_phrase,
        "efecto": "La persona debe aprobar esta frase en el chat; luego rellama con "
                  "confirmado_por_persona=true y frase_confirmacion igual a \u00abfrase\u00bb. "
                  "Tambi\u00e9n vale UXYNGRAPHAR_HUMANO=1 en el proceso del MCP.",
        "como": {"confirmado_por_persona": True, "frase_confirmacion": expected_phrase},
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
