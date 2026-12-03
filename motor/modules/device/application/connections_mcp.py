"""MCP y archivos JSON/TOML para conexiones de agentes."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import herramienta

from .connections import AGENTES, ConfiguracionInvalida, NOMBRE, TOML_INI, TOML_FIN, _inicio  # noqa: E402

def comando_mcp() -> tuple[str, list[str]]:
    """Cómo arranca un agente el servidor MCP: el lanzador instalado o, en la copia del repositorio, uxyngraphar.py."""
    lanzador = herramienta.lanzador() if herramienta.instalada() else ""
    guion = lanzador or str(Path(__file__).resolve().parents[3] / "uxyngraphar.py")
    return sys.executable, [guion, "mcp"]


def _entrada(tipo: str) -> dict:
    exe, args = comando_mcp()
    if tipo == "opencode":
        return {"type": "local", "command": [exe, *args], "enabled": True}
    entrada = {"command": exe, "args": args}
    return {"type": "stdio", **entrada} if tipo == "vscode" else entrada


def _leer_json(ruta: Path) -> dict:
    if not ruta.is_file():
        return {}
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8") or "{}")
    except ValueError:
        raise ConfiguracionInvalida(f"{ruta} no es JSON válido: corrígelo y vuelve a conectar; uxyngraphar no lo toca") from None
    if not isinstance(datos, dict):
        raise ConfiguracionInvalida(f"{ruta} debe ser un objeto JSON; uxyngraphar no lo toca")
    return datos


def _escribir_json(ruta: Path, datos: dict) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_name(ruta.name + ".uxyn-tmp")
    temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporal, ruta)


def _toml_codex() -> Path:
    return _inicio() / ".codex" / "config.toml"


def _bloque_toml() -> str:
    exe, args = comando_mcp()
    return (f"{TOML_INI}\n[mcp_servers.{NOMBRE}]\ncommand = {json.dumps(exe)}\nargs = {json.dumps(args)}\n{TOML_FIN}\n")


def _sin_bloque_toml(texto: str) -> str:
    if TOML_INI not in texto or TOML_FIN not in texto:
        return texto
    antes, _, resto = texto.partition(TOML_INI)
    _, _, despues = resto.partition(TOML_FIN)
    resto_texto = (antes.rstrip("\n") + "\n" + despues.lstrip("\n")).strip("\n")
    return resto_texto + "\n" if resto_texto else ""


def _mcp_conectado(agente: str, proyecto: Path) -> bool | None:
    mcp = AGENTES[agente]["mcp"]
    if not mcp:
        return None
    tipo, rel, clave = mcp
    if tipo == "codex":
        ruta = _toml_codex()
        return ruta.is_file() and TOML_INI in ruta.read_text(encoding="utf-8")
    try:
        datos = _leer_json(proyecto / rel)
    except ConfiguracionInvalida:
        return False
    return NOMBRE in (datos.get(clave) or {})


def _poner_mcp(agente: str, proyecto: Path) -> str | None:
    mcp = AGENTES[agente]["mcp"]
    if not mcp:
        return None
    tipo, rel, clave = mcp
    if tipo == "codex":
        ruta = _toml_codex()
        texto = ruta.read_text(encoding="utf-8") if ruta.is_file() else ""
        nuevo = _sin_bloque_toml(texto).rstrip("\n")
        nuevo = (nuevo + "\n\n" if nuevo else "") + _bloque_toml()
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(nuevo, encoding="utf-8")
        return str(ruta)
    ruta = proyecto / rel
    datos = _leer_json(ruta)
    seccion = datos.get(clave)
    if seccion is not None and not isinstance(seccion, dict):
        raise ConfiguracionInvalida(f"{ruta}: «{clave}» debe ser un objeto; uxyngraphar no lo toca")
    datos[clave] = {**(seccion or {}), NOMBRE: _entrada("vscode" if agente == "copilot" else tipo)}
    _escribir_json(ruta, datos)
    return str(ruta)


def _quitar_mcp(agente: str, proyecto: Path, quedan_otros: bool) -> None:
    mcp = AGENTES[agente]["mcp"]
    if not mcp:
        return
    tipo, rel, clave = mcp
    if tipo == "codex":
        ruta = _toml_codex()
        if not quedan_otros and ruta.is_file():
            resto = _sin_bloque_toml(ruta.read_text(encoding="utf-8"))
            if resto.strip():
                ruta.write_text(resto, encoding="utf-8")
            else:   # solo tenía nuestro bloque: no se deja un config.toml vacío (ni la carpeta, si quedó vacía)
                ruta.unlink()
                if not any(ruta.parent.iterdir()):
                    ruta.parent.rmdir()
        return
    ruta = proyecto / rel
    if not ruta.is_file():
        return
    datos = _leer_json(ruta)
    seccion = datos.get(clave)
    if isinstance(seccion, dict) and NOMBRE in seccion:
        del seccion[NOMBRE]
        if not seccion:
            del datos[clave]
        if datos:
            _escribir_json(ruta, datos)
        else:
            ruta.unlink()

