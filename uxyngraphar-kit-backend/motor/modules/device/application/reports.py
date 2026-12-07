"""Feedback reports sent to a governance system's author (`uxyngraphar reportar`).

Always builds a previewable payload containing only system ref, report type, text, and
minimal OS/Python/kit versions (never project paths, names, or source code).
"""
from __future__ import annotations

import platform
from pathlib import Path

import especificacion as spec
import generar as generate
import remoto as remote

REPORT_TYPES = {"problema": "PROBLEMA", "mejora": "MEJORA", "duda": "DUDA"}
TYPE_LABELS = {"PROBLEMA": "Problema", "MEJORA": "Mejora", "DUDA": "Duda"}
MIN_CHARS, MAX_CHARS = 10, 4000
MAX_IMPROVEMENT_CHARS = 12000


def device_context() -> dict:
    return {
        "kit": spec.VERSION_MOTOR,
        "sistema_operativo": platform.system() or "desconocido",
        "python": ".".join(platform.python_version_tuple()[:2]),
    }


def _installed_version(system_id: str, repo_path: Path | None) -> str | None:
    if not repo_path:
        return None
    return next((m.get("version") for m in generate.instalados(Path(repo_path).resolve()) if m.get("id") == system_id), None)


def build_report(ref: str, kind: str, text: str, repo_path: Path | None = None) -> dict:
    """Build report payload {editor, id, version, tipo, texto, contexto}."""
    match = remote.REFERENCIA.match((ref or "").strip())
    if not match:
        raise ValueError(f"sistema inv\u00e1lido \u00ab{ref}\u00bb (usa id, editor/id o editor/id@versi\u00f3n)")
    key = (kind or "").strip().lower()
    if key not in REPORT_TYPES:
        raise ValueError(f"tipo: uno de {', '.join(REPORT_TYPES)}")
    clean = (text or "").replace("\r\n", "\n").strip()
    if len(clean) < MIN_CHARS:
        raise ValueError(f"cuenta un poco m\u00e1s (al menos {MIN_CHARS} caracteres)")
    limit = MAX_IMPROVEMENT_CHARS if key == "mejora" else MAX_CHARS
    if len(clean) > limit:
        raise ValueError(f"el reporte admite hasta {limit} caracteres")
    system_id = match["id"]
    editor = match["editor"] or (remote.versiones_disponibles().get(system_id) or {}).get("editor")
    if not editor:
        raise ValueError(f"no s\u00e9 de qui\u00e9n es \u00ab{system_id}\u00bb: indica editor/{system_id} (lo ves en \u00abuxyngraphar info {system_id}\u00bb)")
    return {
        "editor": editor,
        "id": system_id,
        "version": match["version"] or _installed_version(system_id, repo_path),
        "tipo": REPORT_TYPES[key],
        "texto": clean,
        "contexto": device_context(),
    }


def installed_proposal(ref: str, proposal_id: str, repo_path: Path | None) -> tuple[Path, object]:
    """Locate (installed_system_dir, PMS proposal) inside `.uxyngraphar/trabajo/<id>/propuestas-de-mejora/`."""
    import importlib

    match = remote.REFERENCIA.match((ref or "").strip())
    if not match:
        raise ValueError(f"sistema inv\u00e1lido \u00ab{ref}\u00bb (usa id, editor/id o editor/id@versi\u00f3n)")
    root = Path(repo_path or Path.cwd()).resolve()
    system_dir = root / systems_folder_name() / match["id"]
    if not (system_dir / "sistema.uxyn.json").is_file():
        raise FileNotFoundError(f"\u00ab{match['id']}\u00bb no est\u00e1 instalado en {root} (usa --repo <proyecto>)")
    proposals_mod = importlib.import_module("uxyn_mejoras")
    return system_dir, proposals_mod.buscar(system_dir, proposal_id)


def systems_folder_name() -> str:
    return spec.base.CARPETA_SISTEMAS_DE_GOBERNANZA


def format_preview(data: dict) -> str:
    ctx = data["contexto"]
    ver_suffix = f"@{data['version']}" if data.get("version") else ""
    lines = [
        f"Para: @{data['editor']} (autor de \u00ab{data['id']}\u00bb)",
        f"Sistema: {data['editor']}/{data['id']}{ver_suffix}",
        f"Tipo: {TYPE_LABELS[data['tipo']]}",
        f"Equipo: uxyngraphar {ctx['kit']} \u00b7 {ctx['sistema_operativo']} \u00b7 Python {ctx['python']}",
        "Texto:",
    ]
    lines += [f"  {line}" for line in data["texto"].splitlines()]
    lines.append("No se env\u00edan rutas, nombres de proyectos ni c\u00f3digo del proyecto. El autor ver\u00e1 tu @usuario.")
    return "\n".join(lines)


def send_report(data: dict) -> dict:
    """Submit the report using the kit session. Return {id, repetido}."""
    if not remote.token():
        raise PermissionError("sin sesi\u00f3n: uxyngraphar iniciar-sesion")
    status, body = remote._pedir_json(  # noqa: SLF001
        f"/sistemas/{data['editor']}/{data['id']}/reportes",
        {"tipo": data["tipo"], "texto": data["texto"], "version": data.get("version"), "contexto": data["contexto"]},
        con_sesion=True,
    )
    if status == 401:
        raise PermissionError("la sesi\u00f3n caduc\u00f3 o se revoc\u00f3: uxyngraphar iniciar-sesion")
    if status == 403:
        raise PermissionError(remote._mensaje(body, "solo puedes reportar sistemas de tu biblioteca"))  # noqa: SLF001
    if status == 404:
        raise remote.NoEncontrado(remote._mensaje(body, f"\u00ab{data['editor']}/{data['id']}\u00bb no existe"))  # noqa: SLF001
    if status >= 400:
        raise remote.SinServidor(remote._mensaje(body, f"el servidor respondi\u00f3 HTTP {status}"))  # noqa: SLF001
    return {"id": body.get("id"), "repetido": bool(body.get("repetido"))}


# 1.x compatibility aliases
esp, generar, remoto = spec, generate, remote
TIPOS, NOMBRES, MINIMO, MAXIMO, MAXIMO_MEJORA = REPORT_TYPES, TYPE_LABELS, MIN_CHARS, MAX_CHARS, MAX_IMPROVEMENT_CHARS
contexto, _version_instalada, armar = device_context, _installed_version, build_report
propuesta_instalada, base_carpeta_sistemas = installed_proposal, systems_folder_name
vista_previa, enviar = format_preview, send_report
