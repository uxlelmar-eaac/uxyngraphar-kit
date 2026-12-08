"""Stdio MCP server (JSON-RPC 2025-06-18) for local AI agents.

Catalog and handlers live in `herramientas_mcp`. Started via `uxyngraphar mcp`.
"""
from __future__ import annotations

import json
import sys

import specification as spec
import mcp_tools as mcp_catalog
import core
import remote
import connections
conexiones = connections

PROTOCOL = "2025-06-18"
TOOLS = mcp_catalog.herramientas_para_list()
project_root = mcp_catalog.raiz_proyecto
call_tool = mcp_catalog.llamar


def handle_message(message: dict) -> dict | None:
    """Process one JSON-RPC request and return its response (None for notifications)."""
    method, req_id = message.get("method"), message.get("id")
    if req_id is None:
        return None
    result: dict
    if method == "initialize":
        try:
            root = mcp_catalog.raiz_proyecto()
            if root:
                core.asegurar_recibos(root, origen="mcp-init")
                core.comprobar(root, alertar=True)
        except Exception as exc:  # noqa: BLE001
            sys.stderr.write(f"uxyngraphar mcp: aviso al comprobar el n\u00facleo: {exc}\n")
        result = {
            "protocolVersion": (message.get("params") or {}).get("protocolVersion") or PROTOCOL,
            "capabilities": {"tools": {}, "prompts": {}},
            "serverInfo": {
                "name": "uxyngraphar",
                "version": spec.VERSION_MOTOR,
                "title": "uxyngraphar gobernanza",
            },
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": mcp_catalog.herramientas_para_list()}
    elif method == "tools/call":
        params = message.get("params") or {}
        try:
            text = mcp_catalog.llamar(str(params.get("name")), params.get("arguments") or {})
            result = {"content": [{"type": "text", "text": text}], "isError": False}
        except (ValueError, OSError, remote.SinServidor, LookupError, FileNotFoundError) as exc:
            result = {"content": [{"type": "text", "text": str(exc)}], "isError": True}
    elif method == "prompts/list":
        result = {"prompts": mcp_catalog.prompts_para_list()}
    elif method == "prompts/get":
        params = message.get("params") or {}
        name = str(params.get("name") or "")
        try:
            text = mcp_catalog.texto_prompt(name, params.get("arguments") or {})
            all_prompts = [*mcp_catalog.PROMPTS_MCP, *mcp_catalog._PROMPTS_LEGACY]
            result = {
                "description": next((p["description"] for p in all_prompts if p["name"] == name), name),
                "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
            }
        except ValueError as exc:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": str(exc)}}
    else:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"m\u00e9todo no soportado: {method}"}}
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def panel_summary(projects: list | None = None) -> dict:
    """Return panel MCP overview: tools by layer, command, and connected agents."""
    import connections

    tools = []
    for item in mcp_catalog.HERRAMIENTAS:
        schema = item.get("inputSchema") or {}
        tools.append({
            "nombre": item["name"],
            "descripcion": item["description"],
            "capa": item.get("_capa") or (item.get("annotations") or {}).get("capa") or "lectura",
            "parametros": list((schema.get("properties") or {}).keys()),
            "requeridos": list(schema.get("required") or []),
        })
    return {
        "protocolo": PROTOCOL,
        "comando": "uxyngraphar mcp",
        "solo_lectura": False,
        "escritura_confirmada": True,
        "capas": ["lectura", "consulta_nucleo", "escritura"],
        "herramientas": tools,
        "mcp_manual": conexiones.mcp_manual(),
        "agentes": conexiones.resumen(list(projects or [])),
    }


def serve(input_stream=None, output_stream=None) -> int:
    input_stream = input_stream or sys.stdin
    output_stream = output_stream or sys.stdout
    for line in input_stream:
        if not line.strip():
            continue
        response: dict | None
        try:
            message = json.loads(line)
        except ValueError:
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "JSON no v\u00e1lido"}}
        else:
            response = handle_message(message) if isinstance(message, dict) else None
        if response is not None:
            output_stream.write(json.dumps(response, ensure_ascii=False) + "\n")
            output_stream.flush()
    return 0


# 1.x compatibility aliases
PROTOCOLO, HERRAMIENTAS = PROTOCOL, TOOLS
raiz_proyecto, llamar = project_root, call_tool
responder, resumen_panel, servir = handle_message, panel_summary, serve
