"""Textos y prompts para conectar agentes (panel Conectar)."""

from __future__ import annotations

import json
from pathlib import Path

from .connections import AGENTES, NOMBRE  # noqa: E402
from .connections_mcp import comando_mcp  # noqa: E402

def mcp_manual() -> dict:
    """Lo que hay que pegar en la configuración de un agente sin conexión automática."""
    exe, args = comando_mcp()
    return {"command": exe, "args": args}


def texto_conectar(agente: str, proyecto: str) -> dict:
    """Texto humano + CLI + JSON MCP para la sección Conectar del panel (copy-paste al agente)."""
    if agente not in AGENTES:
        raise ValueError(f"agente desconocido: {agente}")
    datos = AGENTES[agente]
    ruta = str(Path(proyecto).expanduser().resolve()) if proyecto else "<ruta-del-proyecto>"
    tiene_mcp = bool(datos["mcp"])
    comando_cli = f"uxyngraphar conexiones conectar {agente} {ruta}"
    manual = mcp_manual()
    json_mcp = {"mcpServers": {NOMBRE: manual}}
    pasos = [
        f"Ejecuta en una terminal (desde cualquier carpeta): `{comando_cli}`.",
        f"Eso escribe el bloque de uxyngraphar en `{datos['instrucciones']}`"
        + (" y registra el servidor MCP en la config del agente." if tiene_mcp else
           " (este agente no tiene registro MCP automático)."),
    ]
    if not tiene_mcp:
        pasos.append(
            "Añade a mano el servidor MCP con el JSON de abajo (o el formato que use tu cliente)."
        )
    pasos += [
        "Abre o reinicia el agente en ese proyecto para que cargue el MCP.",
        "Verifica con la tool MCP `estado_proyecto` (o `uxyngraphar estado` en la carpeta del proyecto).",
        "No edites sistemas instalados a mano. Lectura y gobernanza: MCP. Escritura "
        "(instalar/reparar/flujo): solo tras confirmación explícita de la persona.",
    ]
    prompt = (
        f"Conecta este proyecto a uxyngraphar para {datos['nombre']}.\n\n"
        f"Proyecto: `{ruta}`\n"
        f"Agente: `{agente}` ({datos['nombre']})\n\n"
        "Haz exactamente esto:\n"
        + "\n".join(f"{i}. {p}" for i, p in enumerate(pasos, 1))
        + "\n\n"
        f"Comando CLI listo:\n```\n{comando_cli}\n```\n"
    )
    if not tiene_mcp:
        prompt += (
            "\nJSON MCP a registrar a mano:\n```json\n"
            + json.dumps(json_mcp, ensure_ascii=False, indent=2)
            + "\n```\n"
        )
    else:
        prompt += (
            "\nSi el comando CLI no estuviera disponible, registra el MCP con:\n```json\n"
            + json.dumps(json_mcp, ensure_ascii=False, indent=2)
            + "\n```\n"
        )
    return {
        "agente": agente,
        "nombre": datos["nombre"],
        "proyecto": ruta,
        "instrucciones": datos["instrucciones"],
        "mcp_automatico": tiene_mcp,
        "titulo": f"Conectar {datos['nombre']}",
        "pasos": pasos,
        "prompt": prompt,
        "comando_cli": comando_cli,
        "json_mcp": json_mcp,
        "mcp_manual": manual,
    }
