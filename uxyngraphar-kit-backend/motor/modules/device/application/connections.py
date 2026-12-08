"""AI agent connections (Claude Code, Codex, Cursor, Gemini CLI, OpenCode, Grok, Copilot).

Connecting an agent writes the uxyngraphar instructions block and registers the MCP server.
"""
from __future__ import annotations

import os
from pathlib import Path

import kit_home as home_mod
import generate

SERVER_NAME = "uxyngraphar"
STATE_FILE = "conexiones.json"
TOML_START, TOML_END = "# >>> uxyngraphar (MCP)", "# <<< uxyngraphar (MCP)"

AGENTS: dict[str, dict] = {
    "claude": {"nombre": "Claude Code", "carpetas": [".claude"], "programas": ["claude"],
               "instrucciones": "CLAUDE.md", "mcp": ("json", ".mcp.json", "mcpServers")},
    "codex": {"nombre": "Codex", "carpetas": [".codex"], "programas": ["codex"],
              "instrucciones": "AGENTS.md", "mcp": ("codex", None, None)},
    "cursor": {"nombre": "Cursor", "carpetas": [".cursor"], "programas": ["cursor", "cursor-agent"],
               "instrucciones": "AGENTS.md", "mcp": ("json", ".cursor/mcp.json", "mcpServers")},
    "gemini": {"nombre": "Gemini CLI", "carpetas": [".gemini"], "programas": ["gemini"],
               "instrucciones": "GEMINI.md", "mcp": ("json", ".gemini/settings.json", "mcpServers")},
    "opencode": {"nombre": "OpenCode", "carpetas": [".opencode", ".config/opencode"], "programas": ["opencode"],
                 "instrucciones": "AGENTS.md", "mcp": ("opencode", "opencode.json", "mcp")},
    "grok": {"nombre": "Grok CLI", "carpetas": [".grok"], "programas": ["grok"],
             "instrucciones": "AGENTS.md", "mcp": None},
    "copilot": {"nombre": "GitHub Copilot (VS Code)", "carpetas": [".vscode", ".config/Code"], "programas": ["code"],
                "instrucciones": ".github/copilot-instructions.md", "mcp": ("json", ".vscode/mcp.json", "servers")},
}


class InvalidConfig(ValueError):
    """Agent configuration file is not valid JSON; left untouched."""


def _agents_home() -> Path:
    return Path(os.environ.get("UXYNGRAPHAR_INICIO_AGENTES") or Path.home())


def _is_own_folder(agent: str, folder: Path) -> bool:
    """Return True if ~/.codex only contains our own MCP block in config.toml."""
    if agent != "codex" or folder != _toml_codex().parent:
        return False
    try:
        if any(child.name != "config.toml" for child in folder.iterdir()):
            return False
        toml = _toml_codex()
        return not toml.is_file() or not _sin_bloque_toml(toml.read_text(encoding="utf-8", errors="replace")).strip()
    except OSError:
        return False


def detect(agent: str) -> bool:
    """Return True if the agent's config dir or CLI executable is present on this device."""
    import local_ai

    info = AGENTS[agent]
    if any((_agents_home() / c).exists() and not _is_own_folder(agent, _agents_home() / c) for c in info["carpetas"]):
        return True
    return any(local_ai.ejecutable(prog) for prog in info["programas"])


def _write_instructions(agent: str, project: Path) -> str:
    rel = AGENTS[agent]["instrucciones"]
    path = project / rel
    if path.is_symlink():
        return str(path)
    current = path.read_text(encoding="utf-8") if path.is_file() else ""
    updated = generate.insertar_bloque(current, generate.instalados(project))
    if updated != current:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(updated, encoding="utf-8")
    return str(path)


def _remove_instructions(agent: str, project: Path) -> None:
    rel = AGENTS[agent]["instrucciones"]
    if rel in generate.ARCHIVOS_AGENTE:
        return
    path = project / rel
    if path.is_file() and not path.is_symlink():
        remaining = generate.quitar_bloque(path.read_text(encoding="utf-8"))
        if remaining.strip():
            path.write_text(remaining, encoding="utf-8")
        else:
            path.unlink()


def _read_state() -> dict:
    data = home_mod.leer_json(STATE_FILE, {})
    return data if isinstance(data, dict) else {}


def _validate_projects(agent: str, projects: list[str]) -> list[Path]:
    if agent not in AGENTS:
        raise ValueError(f"agente desconocido: {agent}")
    out = []
    for raw in projects:
        path = Path(raw).expanduser().resolve()
        if not (path / generate.base.CARPETA_RAIZ).is_dir():
            raise ValueError(f"{path}: no tiene uxyngraphar; instala alg\u00fan sistema antes de conectar agentes")
        out.append(path)
    return out


def connect(agent: str, projects: list[str]) -> list[dict]:
    done = []
    state = _read_state()
    for project in _validate_projects(agent, projects):
        instructions = _write_instructions(agent, project)
        mcp = _poner_mcp(agent, project)
        known = state.setdefault(agent, [])
        if str(project) not in known:
            known.append(str(project))
        done.append({"proyecto": str(project), "instrucciones": instructions, "mcp": mcp})
    home_mod.escribir_json(STATE_FILE, state)
    return done


def disconnect(agent: str, projects: list[str]) -> list[str]:
    state = _read_state()
    known = state.get(agent, [])
    done = []
    for project in _validate_projects(agent, projects):
        remaining = [p for p in known if p != str(project)]
        _quitar_mcp(agent, project, quedan_otros=bool(remaining))
        _remove_instructions(agent, project)
        known = remaining
        done.append(str(project))
    state[agent] = known
    home_mod.escribir_json(STATE_FILE, state)
    return done


def detach_project(project: Path) -> tuple[list[str], list[str]]:
    """Disconnect all agents from a project being uninstalled. Return (done, issues)."""
    project = Path(project).resolve()
    state = _read_state()
    done: list[str] = []
    issues: list[str] = []
    for agent, info in AGENTS.items():
        known = [p for p in state.get(agent, []) if p != str(project)]
        mcp = info["mcp"]
        try:
            if mcp and mcp[0] == "codex":
                if str(project) in state.get(agent, []) and not known and _mcp_conectado(agent, project):
                    _quitar_mcp(agent, project, quedan_otros=False)
                    done.append(f"{info['nombre']}: bloque MCP retirado de {_toml_codex()}")
            elif mcp and _mcp_conectado(agent, project):
                _quitar_mcp(agent, project, quedan_otros=bool(known))
                done.append(f"{info['nombre']}: MCP retirado de {mcp[1]}")
            inst = project / info["instrucciones"]
            if (info["instrucciones"] not in generate.ARCHIVOS_AGENTE and inst.is_file()
                    and generate.INICIO in inst.read_text(encoding="utf-8", errors="replace")):
                _remove_instructions(agent, project)
                done.append(f"{info['nombre']}: bloque retirado de {info['instrucciones']}")
        except (InvalidConfig, OSError) as exc:
            issues.append(f"{info['nombre']}: {exc}")
        if agent in state:
            state[agent] = known
    home_mod.escribir_json(STATE_FILE, state)
    return done, issues


def leftovers(project: Path) -> list[str]:
    """Report remaining agent MCP entries or instruction blocks in `project`."""
    project = Path(project)
    out = set()
    for agent, info in AGENTS.items():
        mcp = info["mcp"]
        if mcp and mcp[0] != "codex" and _mcp_conectado(agent, project):
            out.add(f"entrada MCP \u00ab{SERVER_NAME}\u00bb en {mcp[1]}")
        inst = project / info["instrucciones"]
        if inst.is_file() and not inst.is_symlink() and generate.INICIO in inst.read_text(encoding="utf-8", errors="replace"):
            out.add(f"bloque de uxyngraphar en {info['instrucciones']}")
    return sorted(out)


def orphan_codex() -> bool:
    """Return True if ~/.codex/config.toml still has our MCP block with no Codex projects."""
    path = _toml_codex()
    return path.is_file() and TOML_START in path.read_text(encoding="utf-8", errors="replace") and not _read_state().get("codex")


def summary(projects: list[str]) -> list[dict]:
    """Return detection and connected-project status for each supported agent."""
    out = []
    state = _read_state()
    for key, info in AGENTS.items():
        connected = []
        for raw in projects:
            path = Path(raw).expanduser().resolve()
            if str(path) not in state.get(key, []) or not (path / generate.base.CARPETA_RAIZ).is_dir():
                continue
            inst = path / info["instrucciones"]
            has_inst = inst.is_file() and generate.INICIO in inst.read_text(encoding="utf-8", errors="replace")
            if has_inst and _mcp_conectado(key, path) is not False:
                connected.append(str(path))
        out.append({
            "id": key, "nombre": info["nombre"], "detectado": detect(key),
            "instrucciones": info["instrucciones"], "mcp": bool(info["mcp"]), "proyectos": connected,
        })
    return out


# 1.x compatibility aliases (defined before submodule imports)
casa, kit_home, generar = home_mod, home_mod, generate
NOMBRE, ESTADO, TOML_INI, TOML_FIN, AGENTES = SERVER_NAME, STATE_FILE, TOML_START, TOML_END, AGENTS
ConfiguracionInvalida, _inicio, _carpeta_propia, detectar = InvalidConfig, _agents_home, _is_own_folder, detect
_poner_instrucciones, _quitar_instrucciones, _estado, _comprobar = _write_instructions, _remove_instructions, _read_state, _validate_projects
conectar, desconectar, retirar_proyecto, restos = connect, disconnect, detach_project, leftovers
codex_huerfano, resumen = orphan_codex, summary

from .connections_mcp import (  # noqa: E402, F401
    _mcp_conectado, _poner_mcp, _quitar_mcp, _sin_bloque_toml, _toml_codex, comando_mcp, mcp_command,
)
from .connections_text import connect_instructions, manual_mcp_config, mcp_manual, texto_conectar  # noqa: E402, F401
