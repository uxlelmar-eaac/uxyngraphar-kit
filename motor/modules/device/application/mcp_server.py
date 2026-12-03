"""uxyngraphar como servidor MCP (stdio) para agentes locales.

Transporte JSON-RPC 2025-06-18. El catálogo y los handlers viven en herramientas_mcp.
Capas: lectura, consulta_nucleo y escritura (esta última con confirmación humana).
Arranque: `uxyngraphar mcp` desde la carpeta del proyecto.
"""

from __future__ import annotations

import json
import sys

import especificacion as esp
import herramientas_mcp as catalogo
import nucleo
import remoto

PROTOCOLO = "2025-06-18"
# Compat: tests y callers antiguos
HERRAMIENTAS = catalogo.herramientas_para_list()
raiz_proyecto = catalogo.raiz_proyecto
llamar = catalogo.llamar


def responder(mensaje: dict) -> dict | None:
    """Una petición JSON-RPC → su respuesta (None para notificaciones)."""
    metodo, ident = mensaje.get("method"), mensaje.get("id")
    if ident is None:
        return None
    resultado: dict
    if metodo == "initialize":
        try:
            raiz = catalogo.raiz_proyecto()
            if raiz:
                nucleo.asegurar_recibos(raiz, origen="mcp-init")
                nucleo.comprobar(raiz, alertar=True)
        except Exception as e:  # noqa: BLE001 — el MCP no debe tumbarse al arrancar
            sys.stderr.write(f"uxyngraphar mcp: aviso al comprobar el núcleo: {e}\n")
        resultado = {
            "protocolVersion": (mensaje.get("params") or {}).get("protocolVersion") or PROTOCOLO,
            "capabilities": {"tools": {}, "prompts": {}},
            "serverInfo": {
                "name": "uxyngraphar",
                "version": esp.VERSION_MOTOR,
                "title": "uxyngraphar gobernanza",
            },
        }
    elif metodo == "ping":
        resultado = {}
    elif metodo == "tools/list":
        resultado = {"tools": catalogo.herramientas_para_list()}
    elif metodo == "tools/call":
        params = mensaje.get("params") or {}
        try:
            texto = catalogo.llamar(str(params.get("name")), params.get("arguments") or {})
            resultado = {"content": [{"type": "text", "text": texto}], "isError": False}
        except (ValueError, OSError, remoto.SinServidor, LookupError, FileNotFoundError) as e:
            resultado = {"content": [{"type": "text", "text": str(e)}], "isError": True}
    elif metodo == "prompts/list":
        resultado = {"prompts": catalogo.prompts_para_list()}
    elif metodo == "prompts/get":
        params = mensaje.get("params") or {}
        nombre = str(params.get("name") or "")
        try:
            texto = catalogo.texto_prompt(nombre, params.get("arguments") or {})
            todos_prompts = [*catalogo.PROMPTS_MCP, *catalogo._PROMPTS_LEGACY]
            resultado = {
                "description": next((p["description"] for p in todos_prompts if p["name"] == nombre), nombre),
                "messages": [{"role": "user", "content": {"type": "text", "text": texto}}],
            }
        except ValueError as e:
            return {"jsonrpc": "2.0", "id": ident, "error": {"code": -32602, "message": str(e)}}
    else:
        return {"jsonrpc": "2.0", "id": ident, "error": {"code": -32601, "message": f"método no soportado: {metodo}"}}
    return {"jsonrpc": "2.0", "id": ident, "result": resultado}


def resumen_panel(proyectos: list | None = None) -> dict:
    """Datos para la sección MCP del panel: herramientas por capa, comando y agentes."""
    import conexiones
    herramientas = []
    for t in catalogo.HERRAMIENTAS:
        esquema = t.get("inputSchema") or {}
        herramientas.append({
            "nombre": t["name"],
            "descripcion": t["description"],
            "capa": t.get("_capa") or (t.get("annotations") or {}).get("capa") or "lectura",
            "parametros": list((esquema.get("properties") or {}).keys()),
            "requeridos": list(esquema.get("required") or []),
        })
    return {
        "protocolo": PROTOCOLO,
        "comando": "uxyngraphar mcp",
        "solo_lectura": False,
        "escritura_confirmada": True,
        "capas": ["lectura", "consulta_nucleo", "escritura"],
        "herramientas": herramientas,
        "mcp_manual": conexiones.mcp_manual(),
        "agentes": conexiones.resumen(list(proyectos or [])),
    }


def servir(entrada=None, salida=None) -> int:
    entrada = entrada or sys.stdin
    salida = salida or sys.stdout
    for linea in entrada:
        if not linea.strip():
            continue
        respuesta: dict | None
        try:
            mensaje = json.loads(linea)
        except ValueError:
            respuesta = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "JSON no válido"}}
        else:
            respuesta = responder(mensaje) if isinstance(mensaje, dict) else None
        if respuesta is not None:
            salida.write(json.dumps(respuesta, ensure_ascii=False) + "\n")
            salida.flush()
    return 0
