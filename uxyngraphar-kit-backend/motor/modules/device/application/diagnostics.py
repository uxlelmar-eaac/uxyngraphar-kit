"""Device and registered-projects diagnostics report (`uxyngraphar diagnostico`, M-17/M-28)."""
from __future__ import annotations

import json
import os
import platform
import shutil
import sys
from pathlib import Path

import casa as home_mod
import especificacion as spec
import fuentes as sources_mod
import generar as generate
import herramienta as tool_mod
import protecciones as protections
import proyectos as projects_mod
import repo
import transaccion as transaction
import vocabulario as vocabulary

base = spec.base


def _project_report(path: str, versions: dict[str, str]) -> dict:
    root = Path(path)
    row: dict = {"ruta": path, "nombre": root.name, "existe": root.is_dir()}
    if not row["existe"]:
        return row
    row["tipo"] = "actual" if (root / base.CARPETA_RAIZ).is_dir() else "sin_uxyngraphar"
    if row["tipo"] != "actual":
        return row
    rows = repo.estado(root, versiones=versions)
    row["sistemas"] = len(rows)
    row["alterados"] = [r["id"] for r in rows if not r["integro"]]
    row["actualizables"] = [r["id"] for r in rows if r["actualizable"]]
    row["interrumpida"] = bool(transaction.interrumpida(root))
    row["ocupado"] = bool(transaction.ocupado(root))
    flow_path = generate.ruta_flujo(root)
    if flow_path.is_file():
        try:
            errors = spec.validar_flujo(generate.leer_flujo(root), {m["id"] for m in generate.instalados(root)})
        except ValueError as exc:
            errors = [f"no es JSON v\u00e1lido: {exc}"]
        row["flujo"] = errors or "v\u00e1lido"
    else:
        row["flujo"] = "no existe"
    row["archivos_agente"] = {
        name: (root / name).is_file() and generate.INICIO in (root / name).read_text(encoding="utf-8", errors="replace")
        for name in generate.ARCHIVOS_AGENTE
    }
    try:
        claude_path = root / protections.CLAUDE
        cfg = protections.leer_ajustes_claude(claude_path) if claude_path.is_file() else {}
        deny = set(cfg.get("permissions", {}).get("deny", []))
        missing = [r for r in protections.reglas_deny(generate.instalados(root)) if r not in deny]
        row["protecciones"] = "al d\u00eda" if not missing else f"faltan {len(missing)} reglas (uxyngraphar reparar --proyectos)"
    except ValueError as exc:
        row["protecciones"] = str(exc)
    row["vocabulario_pendiente"] = vocabulary.pendientes(root)
    import memorias_repo

    row["memorias_propuestas"] = memorias_repo.propuestas(root)
    return row


def build_report(network: bool = True) -> dict:
    home = home_mod.carpeta()
    active = tool_mod.ar.version_activa(str(home))
    data: dict = {
        "uxyngraphar": {
            "version": tool_mod.version(), "instalada": tool_mod.instalada(), "activa": active,
            "guardadas": tool_mod.ar.versiones_guardadas(str(home)), "carpeta": str(home),
        },
        "sistema": {"python": sys.version.split()[0], "ejecutable": sys.executable, "so": platform.platform()},
        "comando": {
            "lanzador": tool_mod.lanzador(), "en_path": bool(shutil.which("uxyngraphar")),
            "path_bin": tool_mod.ar.en_path(tool_mod.ar.carpeta_bin(str(home))),
        },
    }
    if network:
        data["uxyngraphar"]["ultima"] = tool_mod.ultima()
    import panel

    panel_state = home_mod.leer_json(panel.ESTADO, None)
    data["panel"] = ("abierto" if panel.panel_abierto() else "panel.json hu\u00e9rfano (uxyngraphar reparar)") if panel_state else "cerrado"
    versions = sources_mod.versiones()
    data["proyectos"] = []
    for path in projects_mod.listar():
        try:
            data["proyectos"].append(_project_report(path, versions))
        except Exception as exc:  # noqa: BLE001
            data["proyectos"].append({"ruta": path, "nombre": Path(path).name, "error": f"{type(exc).__name__}: {exc}"})
    return data


def anonymize(data: dict) -> dict:
    """Replace user home directory and full project paths with anonymized placeholders."""
    text = json.dumps(data, ensure_ascii=False)
    for proj in data.get("proyectos", []):
        text = text.replace(json.dumps(proj["ruta"], ensure_ascii=False)[1:-1], f"<proyecto {proj['nombre']}>")
    folder = data.get("uxyngraphar", {}).get("carpeta", "")
    if folder and not folder.startswith(str(Path.home())):
        text = text.replace(json.dumps(folder, ensure_ascii=False)[1:-1], "<carpeta de uxyngraphar>")
    for user_home in {str(Path.home()), str(Path.home().resolve()), os.path.expanduser("~")}:
        text = text.replace(json.dumps(user_home, ensure_ascii=False)[1:-1], "~")
    return json.loads(text)


def format_text(data: dict) -> str:
    ux, sys_info = data["uxyngraphar"], data["sistema"]
    kind = "instalada" if ux["instalada"] else "copia del repositorio"
    active_str = ux["activa"] or "\u2014"
    saved_str = ", ".join(ux["guardadas"]) or "\u2014"
    lines = [f"uxyngraphar {ux['version']} ({kind}); activa: {active_str}; guardadas: {saved_str}", f"carpeta: {ux['carpeta']}"]
    if "ultima" in ux:
        latest = ux["ultima"]
        new_note = " (hay una nueva)" if latest.get("hay_nueva") else ""
        err_note = f" \u2014 sin red: {latest['error']}" if latest.get("error") else ""
        lines.append(f"\u00faltima publicada: {latest.get('ultima') or '?'}{new_note}{err_note}")
    launcher_str = data["comando"]["lanzador"] or "\u2014"
    in_path_str = "s\u00ed" if data["comando"]["en_path"] else "no"
    lines += [
        f"Python {sys_info['python']} ({sys_info['ejecutable']}) en {sys_info['so']}",
        f"comando: {launcher_str}; en el PATH: {in_path_str}",
        f"panel: {data['panel']}", "", "Proyectos:",
    ]
    if not data["proyectos"]:
        lines.append("  (ninguno en la lista: a\u00f1ade uno con \u00abuxyngraphar proyectos agregar RUTA\u00bb)")
    for proj in data["proyectos"]:
        if proj.get("error") or not proj.get("existe"):
            lines.append(f"  {proj['nombre']}: {proj.get('error') or 'la carpeta ya no existe'}")
            continue
        if proj["tipo"] != "actual":
            lines.append(f"  {proj['nombre']}: sin uxyngraphar")
            continue
        parts = [f"{proj['sistemas']} sistemas"]
        parts += [f"alterados: {', '.join(proj['alterados'])}"] if proj["alterados"] else []
        parts += [f"actualizables: {', '.join(proj['actualizables'])}"] if proj["actualizables"] else []
        parts += ["cambio interrumpido (reparar)"] if proj["interrumpida"] else []
        flow_val = proj["flujo"] if isinstance(proj["flujo"], str) else "; ".join(proj["flujo"])
        parts += [f"flujo.uxyn.json: {flow_val}"]
        missing_agent = [n for n, ok in proj["archivos_agente"].items() if not ok]
        parts += [f"sin bloque en {', '.join(missing_agent)}"] if missing_agent else []
        parts += [f"protecciones: {proj['protecciones']}"]
        parts += [f"{proj['vocabulario_pendiente']} fichas con status heredados"] if proj["vocabulario_pendiente"] else []
        parts += [f"{proj['memorias_propuestas']} memorias propuestas por aprobar"] if proj.get("memorias_propuestas") else []
        lines.append(f"  {proj['nombre']}: " + "; ".join(parts))
    return "\n".join(lines) + "\n"


def build_warnings(network: bool = True) -> list[dict]:
    """Build actionable dashboard warnings: [{tipo, mensaje, accion, ruta}]."""
    import nucleo

    data = build_report(network)
    out = []
    latest = data["uxyngraphar"].get("ultima") or {}
    if latest.get("hay_nueva"):
        out.append({"tipo": "version", "mensaje": f"Hay una versi\u00f3n nueva de uxyngraphar: {latest['ultima']}.", "accion": "actualizar", "ruta": ""})
    for proj in data["proyectos"]:
        if proj.get("tipo") != "actual":
            continue
        if proj["interrumpida"]:
            out.append({"tipo": "interrumpida", "mensaje": f"{proj['nombre']}: un cambio qued\u00f3 a medias.", "accion": "reparar", "ruta": proj["ruta"]})
        if proj.get("alterados"):
            ids = ", ".join(proj["alterados"][:5])
            more = f" (+{len(proj['alterados']) - 5})" if len(proj["alterados"]) > 5 else ""
            out.append({"tipo": "integridad", "mensaje": f"{proj['nombre']}: sistema(s) alterado(s): {ids}{more}. Reinstala o repara.", "accion": "reparar", "ruta": proj["ruta"]})
        try:
            if base.flujo_cambiado_fuera(Path(proj["ruta"])):
                out.append({"tipo": "flujo", "mensaje": f"{proj['nombre']}: flujo.uxyn.json cambi\u00f3 fuera del panel/CLI.", "accion": "abrir", "ruta": proj["ruta"]})
        except OSError:
            pass
        prot = proj.get("protecciones") or ""
        if isinstance(prot, str) and prot not in ("al d\u00eda", "") and not prot.startswith("v\u00e1lido"):
            if "faltan" in prot or "Error" in prot or "error" in prot.lower():
                out.append({"tipo": "protecciones", "mensaje": f"{proj['nombre']}: protecciones {prot}", "accion": "reparar", "ruta": proj["ruta"]})
        if proj["actualizables"]:
            out.append({"tipo": "actualizable", "mensaje": f"{proj['nombre']}: {len(proj['actualizables'])} sistema(s) con versi\u00f3n nueva.", "accion": "abrir", "ruta": proj["ruta"]})
        if isinstance(proj["flujo"], list):
            out.append({"tipo": "flujo", "mensaje": f"{proj['nombre']}: flujo.uxyn.json no es v\u00e1lido.", "accion": "reparar", "ruta": proj["ruta"]})
        if proj["vocabulario_pendiente"]:
            out.append({"tipo": "vocabulario", "mensaje": f"{proj['nombre']}: {proj['vocabulario_pendiente']} ficha(s) con status antiguos.", "accion": "abrir", "ruta": proj["ruta"]})
        if proj.get("memorias_propuestas"):
            out.append({"tipo": "memorias", "mensaje": f"{proj['nombre']}: {proj['memorias_propuestas']} memoria(s) propuesta(s) por el agente esperan tu decisi\u00f3n.", "accion": "abrir", "ruta": proj["ruta"]})
        try:
            nucleo.asegurar_recibos(Path(proj["ruta"]), origen="avisos")
        except OSError:
            pass
    for alert in nucleo.alertas(limite=10, solo_no_vistas=True):
        out.append({"tipo": alert.get("tipo") or "alerta", "mensaje": alert.get("mensaje") or "", "accion": "abrir", "ruta": alert.get("proyecto") or ""})
    return out


# 1.x compatibility aliases
casa, fuentes, esp, generar = home_mod, sources_mod, spec, generate
herramienta, protecciones, proyectos, transaccion, vocabulario = tool_mod, protections, projects_mod, transaction, vocabulary
_proyecto, anonimizar, texto = _project_report, anonymize, format_text


def informe(red: bool = True) -> dict:
    return build_report(network=red)


def avisos(red: bool = True) -> list[dict]:
    return build_warnings(network=red)
