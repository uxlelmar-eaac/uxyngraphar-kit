"""MCP server registration helpers for agent JSON/TOML config files."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import herramienta as tool_mod

from .connections import AGENTES, NOMBRE, TOML_FIN, TOML_INI, ConfiguracionInvalida, _inicio  # noqa: E402


def mcp_command() -> tuple[str, list[str]]:
    """Return (executable, args) used by an agent to launch the uxyngraphar MCP server."""
    launcher = tool_mod.lanzador() if tool_mod.instalada() else ""
    script = launcher or str(Path(__file__).resolve().parents[3] / "uxyngraphar.py")
    return sys.executable, [script, "mcp"]


def _mcp_entry(kind: str) -> dict:
    exe, args = mcp_command()
    if kind == "opencode":
        return {"type": "local", "command": [exe, *args], "enabled": True}
    entry = {"command": exe, "args": args}
    return {"type": "stdio", **entry} if kind == "vscode" else entry


def _read_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8") or "{}")
    except ValueError:
        raise ConfiguracionInvalida(
            f"{path} no es JSON v\u00e1lido: corr\u00edgelo y vuelve a conectar; uxyngraphar no lo toca"
        ) from None
    if not isinstance(data, dict):
        raise ConfiguracionInvalida(f"{path} debe ser un objeto JSON; uxyngraphar no lo toca")
    return data


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".uxyn-tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _codex_toml() -> Path:
    return _inicio() / ".codex" / "config.toml"


def _toml_block() -> str:
    exe, args = mcp_command()
    return f"{TOML_INI}\n[mcp_servers.{NOMBRE}]\ncommand = {json.dumps(exe)}\nargs = {json.dumps(args)}\n{TOML_FIN}\n"


def _strip_toml_block(text: str) -> str:
    if TOML_INI not in text or TOML_FIN not in text:
        return text
    before, _, rest = text.partition(TOML_INI)
    _, _, after = rest.partition(TOML_FIN)
    remaining = (before.rstrip("\n") + "\n" + after.lstrip("\n")).strip("\n")
    return remaining + "\n" if remaining else ""


def _is_mcp_connected(agent: str, project: Path) -> bool | None:
    mcp = AGENTES[agent]["mcp"]
    if not mcp:
        return None
    kind, rel, key = mcp
    if kind == "codex":
        path = _codex_toml()
        return path.is_file() and TOML_INI in path.read_text(encoding="utf-8")
    try:
        data = _read_json(project / rel)
    except ConfiguracionInvalida:
        return False
    return NOMBRE in (data.get(key) or {})


def _install_mcp(agent: str, project: Path) -> str | None:
    mcp = AGENTES[agent]["mcp"]
    if not mcp:
        return None
    kind, rel, key = mcp
    if kind == "codex":
        path = _codex_toml()
        text = path.read_text(encoding="utf-8") if path.is_file() else ""
        updated = _strip_toml_block(text).rstrip("\n")
        updated = (updated + "\n\n" if updated else "") + _toml_block()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(updated, encoding="utf-8")
        return str(path)
    path = project / rel
    data = _read_json(path)
    section = data.get(key)
    if section is not None and not isinstance(section, dict):
        raise ConfiguracionInvalida(f"{path}: \u00ab{key}\u00bb debe ser un objeto; uxyngraphar no lo toca")
    data[key] = {**(section or {}), NOMBRE: _mcp_entry("vscode" if agent == "copilot" else kind)}
    _write_json(path, data)
    return str(path)


def _remove_mcp(agent: str, project: Path, has_other_projects: bool) -> None:
    mcp = AGENTES[agent]["mcp"]
    if not mcp:
        return
    kind, rel, key = mcp
    if kind == "codex":
        path = _codex_toml()
        if not has_other_projects and path.is_file():
            remaining = _strip_toml_block(path.read_text(encoding="utf-8"))
            if remaining.strip():
                path.write_text(remaining, encoding="utf-8")
            else:
                path.unlink()
                if not any(path.parent.iterdir()):
                    path.parent.rmdir()
        return
    path = project / rel
    if not path.is_file():
        return
    data = _read_json(path)
    section = data.get(key)
    if isinstance(section, dict) and NOMBRE in section:
        del section[NOMBRE]
        if not section:
            del data[key]
        if data:
            _write_json(path, data)
        else:
            path.unlink()


# 1.x compatibility aliases
herramienta = tool_mod
comando_mcp, _entrada, _leer_json, _escribir_json = mcp_command, _mcp_entry, _read_json, _write_json
_toml_codex, _bloque_toml, _sin_bloque_toml = _codex_toml, _toml_block, _strip_toml_block
_mcp_conectado, _poner_mcp = _is_mcp_connected, _install_mcp


def _quitar_mcp(agente: str, proyecto: Path, quedan_otros: bool) -> None:
    return _remove_mcp(agente, proyecto, quedan_otros)
