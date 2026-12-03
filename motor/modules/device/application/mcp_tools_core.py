"""Catálogo de herramientas MCP de uxyngraphar (fuente única).

Capas: lectura · consulta_nucleo · escritura.
La escritura nunca es autónoma: exige UXYNGRAPHAR_HUMANO=1 o confirmado_por_persona + frase_confirmacion.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

import especificacion as esp
import generar
import nucleo
import remoto
import repo

base = esp.base
MAX_TEXTO = 60_000
MAX_BUSCAR = 30
LECTURAS_NUCLEO = (
    "readme.uxyn.md", "sistema.uxyn.md", "limites.uxyn.md", "permisos.uxyn.md", "memorias.uxyn.md",
)
EXTENSIONES_PIEZA = {".md", ".json", ".txt", ".uxyn.md"}
_ID_OK = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def _tool(name: str, description: str, capa: str, properties: dict | None = None,
          required: list[str] | None = None) -> dict:
    props = dict(properties or {})
    req = list(required or [])
    if capa == "escritura":
        props.setdefault("confirmado_por_persona", {
            "type": "boolean",
            "description": "true solo si la persona aprobó en este chat la frase_confirmacion",
        })
        props.setdefault("frase_confirmacion", {
            "type": "string",
            "description": "Debe coincidir con la frase del intento previo (p. ej. INSTALAR id)",
        })
    esquema: dict = {"type": "object", "properties": props}
    if req:
        esquema["required"] = req
    return {
        "name": name,
        "description": f"[{capa}] {description}",
        "inputSchema": esquema,
        "annotations": {"capa": capa},
        "_capa": capa,
    }


HERRAMIENTAS: list[dict] = [
    _tool("buscar_sistemas", "Busca sistemas en el catálogo remoto por el problema que resuelven.",
          "lectura",
          {"texto": {"type": "string", "description": "Qué problema quieres resolver"},
           "limite": {"type": "integer", "description": f"Máximo de resultados (1–{MAX_BUSCAR}, defecto 15)"}},
          ["texto"]),
    _tool("sistemas_del_proyecto",
          "Sistemas instalados en este proyecto: activación, familia, motor, integridad y recibo.",
          "lectura"),
    _tool("verificar_integridad",
          "Comprueba integridad y recibo externo. isError si hay alteración.",
          "consulta_nucleo",
          {"id": {"type": "string", "description": "Id del sistema; vacío = todos"}}),
    _tool("leer_sistema",
          "Lee piezas de un sistema instalado solo si está íntegro. Por defecto el núcleo; opcional piezas[].",
          "lectura",
          {"id": {"type": "string"},
           "piezas": {"type": "array", "items": {"type": "string"},
                      "description": "Rutas relativas (p. ej. readme.uxyn.md, skills/x/SKILL.md)"}},
          ["id"]),
    _tool("flujo",
          "Flujo activo (.uxyngraphar/flujo.uxyn.json) y presets del proyecto; aviso si cambió fuera del motor.",
          "lectura"),
    _tool("permisos_del_sistema",
          "Permisos del manifiesto y permisos.uxyn.md de un sistema íntegro.",
          "lectura", {"id": {"type": "string"}}, ["id"]),
    _tool("estado_proyecto",
          "Motor, integridad, flujo, protecciones y avisos compactos de este proyecto.",
          "consulta_nucleo"),
    _tool("alertas",
          "Alertas locales (integridad, flujo, protecciones). Por defecto solo no vistas.",
          "consulta_nucleo",
          {"limite": {"type": "integer", "description": "Máximo (1–100, defecto 30)"},
           "solo_no_vistas": {"type": "boolean", "description": "Por defecto true"}}),
    _tool("leer_indice", "Contenido de .uxyngraphar/indice.uxyn.md.", "lectura"),
    _tool("listar_piezas_sistema",
          "Árbol de archivos legibles de un sistema íntegro (md/json bajo el sistema).",
          "lectura", {"id": {"type": "string"}}, ["id"]),
    _tool("leer_pieza",
          "Lee un archivo relativo de un sistema íntegro (sin path escape; solo texto).",
          "lectura",
          {"id": {"type": "string"}, "ruta": {"type": "string", "description": "Ruta relativa dentro del sistema"}},
          ["id", "ruta"]),
    _tool("memorias_vigentes",
          "Memorias del proyecto (.uxyngraphar/trabajo/*/memorias/), solo lectura.",
          "lectura",
          {"id": {"type": "string", "description": "Filtrar por sistema; vacío = todos"}}),
    _tool("diagnostico",
          "Avisos del diagnóstico del motor para este proyecto (integridad, flujo, protecciones…).",
          "consulta_nucleo"),
    _tool("guia_mcp",
          "Guía corta: qué herramienta MCP usar y cuándo; reglas de escritura confirmada.",
          "lectura"),
    _tool("instalar_sistema",
          "Instala uno o más sistemas en el proyecto (desde caché/catálogo). Requiere confirmación.",
          "escritura",
          {"ids": {"type": "array", "items": {"type": "string"}, "description": "Ids a instalar"},
           "base": {"type": "string", "description": "Opcional: sistema base (trabajar_con)"}},
          ["ids"]),
    _tool("actualizar_sistema",
          "Actualiza sistemas instalados a la versión del catálogo/caché. Requiere confirmación.",
          "escritura",
          {"ids": {"type": "array", "items": {"type": "string"},
                   "description": "Ids; vacío = todos actualizables"},
           "forzar": {"type": "boolean", "description": "Reinstalar aunque la versión coincida"}}),
    _tool("quitar_sistema",
          "Quita un sistema instalado del proyecto. Destructivo. Requiere confirmación.",
          "escritura",
          {"id": {"type": "string"},
           "con_trabajo": {"type": "boolean", "description": "También borrar .uxyngraphar/trabajo/<id>"}},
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

_POR_NOMBRE = {t["name"]: t for t in HERRAMIENTAS}


def herramientas_para_list() -> list[dict]:
    """MCP tools/list schema: canonical English tools by default (+ ES aliases if UXYNGRAPHAR_MCP_LEGACY_TOOLS=1)."""
    import env_aliases
    import mcp_aliases
    salida = [mcp_aliases.tool_schema_to_en(t) for t in HERRAMIENTAS]
    if env_aliases.env_bool("UXYNGRAPHAR_MCP_LEGACY_TOOLS"):
        for t in HERRAMIENTAS:
            item = {k: v for k, v in t.items() if not k.startswith("_")}
            if item["name"] not in {x["name"] for x in salida}:
                salida.append(item)
    return salida


def raiz_proyecto(desde: Path | None = None) -> Path | None:
    """La carpeta más cercana (hacia arriba) que tiene `.uxyngraphar/`."""
    import env_aliases
    actual = (desde or Path(env_aliases.env_get("UXYNGRAPHAR_PROJECT") or os.getcwd())).resolve()
    for carpeta in (actual, *actual.parents):
        if (carpeta / base.CARPETA_RAIZ).is_dir():
            return carpeta
    return None


def _proyecto() -> Path:
    raiz = raiz_proyecto()
    if not raiz:
        raise ValueError("Esta carpeta no tiene uxyngraphar: la persona puede instalar sistemas desde el panel o Conectar.")
    return raiz


def _json(datos) -> str:
    return json.dumps(datos, ensure_ascii=False, indent=1)


def _exigir_integro(raiz: Path, pid: str) -> dict:
    inf = nucleo.comprobar(raiz, pid, alertar=True)
    sis = (inf["sistemas"] or [{}])[0]
    if not sis.get("integro"):
        raise ValueError(nucleo.mensaje_sistema_alterado(pid))
    return sis


def _carpeta_sistema(raiz: Path, pid: str) -> Path:
    if not pid or not _ID_OK.match(pid):
        raise ValueError(f"Id de sistema no válido: «{pid}»")
    carpeta = raiz / base.CARPETA_SISTEMAS_DE_GOBERNANZA / pid
    if not (carpeta / base.MANIFIESTO).is_file():
        raise ValueError(f"No hay un sistema «{pid}» instalado en este proyecto.")
    return carpeta


def _humano_ok(argumentos: dict, frase_esperada: str) -> None:
    if os.environ.get(base.VARIABLE_HUMANO, "").strip() in ("1", "true", "sí", "si", "yes"):
        return
    if argumentos.get("confirmado_por_persona") is True and str(argumentos.get("frase_confirmacion") or "").strip() == frase_esperada:
        return
    raise ValueError(_json({
        "requiere_confirmacion": True,
        "frase": frase_esperada,
        "efecto": "La persona debe aprobar esta frase en el chat; luego rellama con "
                  "confirmado_por_persona=true y frase_confirmacion igual a «frase». "
                  "También vale UXYNGRAPHAR_HUMANO=1 en el proceso del MCP.",
        "como": {"confirmado_por_persona": True, "frase_confirmacion": frase_esperada},
    }))


def _ext_ok(ruta: Path) -> bool:
    nombre = ruta.name.lower()
    if nombre.endswith(".uxyn.md") or nombre.endswith(".uxyn.json"):
        return True
    return ruta.suffix.lower() in {".md", ".json", ".txt"}


def _resolver_pieza(carpeta: Path, rel: str) -> Path:
    rel = str(rel or "").replace("\\", "/").strip().lstrip("/")
    if not rel or ".." in rel.split("/") or rel.startswith(".") or "/." in f"/{rel}":
        raise ValueError(f"Ruta de pieza no permitida: «{rel}»")
    destino = (carpeta / rel).resolve()
    try:
        destino.relative_to(carpeta.resolve())
    except ValueError:
        raise ValueError(f"Ruta fuera del sistema: «{rel}»") from None
    if not destino.is_file():
        raise ValueError(f"No existe el archivo «{rel}» en el sistema.")
    if not _ext_ok(destino):
        raise ValueError(f"Tipo de archivo no legible por MCP: «{rel}»")
    return destino
