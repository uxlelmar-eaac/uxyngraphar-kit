"""Copy-paste prompts and CLI/MCP setup payloads for the panel Connect section."""
from __future__ import annotations

import json
from pathlib import Path

from .connections import AGENTES, NOMBRE  # noqa: E402
from .connections_mcp import comando_mcp  # noqa: E402


def manual_mcp_config() -> dict:
    """Return the command/args snippet for agents without automatic MCP registration."""
    exe, args = comando_mcp()
    return {"command": exe, "args": args}


def connect_instructions(agent: str, project: str) -> dict:
    """Return human steps, CLI command, MCP JSON, and copy-paste prompt for an agent."""
    if agent not in AGENTES:
        raise ValueError(f"agente desconocido: {agent}")
    info = AGENTES[agent]
    path = str(Path(project).expanduser().resolve()) if project else "<ruta-del-proyecto>"
    has_mcp = bool(info["mcp"])
    cli_cmd = f"uxyngraphar conexiones conectar {agent} {path}"
    manual = manual_mcp_config()
    mcp_json = {"mcpServers": {NOMBRE: manual}}
    steps = [
        f"Ejecuta en una terminal (desde cualquier carpeta): `{cli_cmd}`.",
        f"Eso escribe el bloque de uxyngraphar en `{info['instrucciones']}`"
        + (" y registra el servidor MCP en la config del agente." if has_mcp
           else " (este agente no tiene registro MCP autom\u00e1tico)."),
    ]
    if not has_mcp:
        steps.append("A\u00f1ade a mano el servidor MCP con el JSON de abajo (o el formato que use tu cliente).")
    steps += [
        "Abre o reinicia el agente en ese proyecto para que cargue el MCP.",
        "Verifica con la tool MCP `estado_proyecto` (o `uxyngraphar estado` en la carpeta del proyecto).",
        "No edites sistemas instalados a mano. Lectura y gobernanza: MCP. Escritura "
        "(instalar/reparar/flujo): solo tras confirmaci\u00f3n expl\u00edcita de la persona.",
    ]
    prompt = (
        f"Conecta este proyecto a uxyngraphar para {info['nombre']}.\n\n"
        f"Proyecto: `{path}`\n"
        f"Agente: `{agent}` ({info['nombre']})\n\n"
        "Haz exactamente esto:\n"
        + "\n".join(f"{i}. {step}" for i, step in enumerate(steps, 1))
        + f"\n\nComando CLI listo:\n```\n{cli_cmd}\n```\n"
    )
    json_block = json.dumps(mcp_json, ensure_ascii=False, indent=2)
    if not has_mcp:
        prompt += f"\nJSON MCP a registrar a mano:\n```json\n{json_block}\n```\n"
    else:
        prompt += f"\nSi el comando CLI no estuviera disponible, registra el MCP con:\n```json\n{json_block}\n```\n"
    return {
        "agente": agent,
        "nombre": info["nombre"],
        "proyecto": path,
        "instrucciones": info["instrucciones"],
        "mcp_automatico": has_mcp,
        "titulo": f"Conectar {info['nombre']}",
        "pasos": steps,
        "prompt": prompt,
        "comando_cli": cli_cmd,
        "json_mcp": mcp_json,
        "mcp_manual": manual,
    }


# 1.x compatibility aliases
mcp_manual, texto_conectar = manual_mcp_config, connect_instructions
