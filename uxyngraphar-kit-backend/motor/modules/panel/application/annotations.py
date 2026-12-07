"""Review annotations (notes and highlights) on files of a local catalog system.

Stored in `.anotaciones.json` at catalog root (never inside the system folder),
so validation, zip packaging, and installs stay unaffected.
"""
from __future__ import annotations

import json
import os
import secrets
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import catalogo as catalog

FILE_NAME = ".anotaciones.json"
TYPES = ("nota", "resaltado")
STATES = ("abierta", "resuelta")
MAX_QUOTE = 4000
MAX_NOTE = 2000
MAX_PER_SYSTEM = 500


def _annotations_file(root: Path | None = None) -> Path:
    return catalog.catalogo(root) / FILE_NAME


def _read_all(root: Path | None = None) -> dict:
    try:
        data = json.loads(_annotations_file(root).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data.get("sistemas", {}) if isinstance(data, dict) and isinstance(data.get("sistemas"), dict) else {}


def _write_all(systems: dict, root: Path | None = None) -> None:
    path = _annotations_file(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".anotaciones-", suffix=".tmp", dir=path.parent)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump({"formato": 1, "sistemas": systems}, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(tmp, path)


def _ensure_exists(system_id: str, root: Path | None) -> None:
    if not system_id or "/" in system_id or system_id.startswith(".") or not (catalog.catalogo(root) / system_id).is_dir():
        raise ValueError(f"no existe el sistema \u00ab{system_id}\u00bb en el cat\u00e1logo")


def list_annotations(system_id: str, root: Path | None = None) -> list[dict]:
    """Return annotations for a system in creation order."""
    _ensure_exists(system_id, root)
    return [item for item in _read_all(root).get(system_id, []) if isinstance(item, dict)]


def create_annotation(
    system_id: str,
    file_rel: str,
    kind: str,
    quote: str,
    start: int,
    end: int,
    note: str = "",
    root: Path | None = None,
) -> dict:
    _ensure_exists(system_id, root)
    if kind not in TYPES:
        raise ValueError(f"tipo: uno de {', '.join(TYPES)}")
    quote = str(quote or "")
    if not quote.strip():
        raise ValueError("cita: selecciona un fragmento del archivo")
    if len(quote) > MAX_QUOTE:
        raise ValueError(f"cita: como mucho {MAX_QUOTE} caracteres")
    note = str(note or "").strip()
    if kind == "nota" and not note:
        raise ValueError("nota: escribe qu\u00e9 quieres que cambie")
    if len(note) > MAX_NOTE:
        raise ValueError(f"nota: como mucho {MAX_NOTE} caracteres")
    catalog.leer_archivo(system_id, file_rel, root)
    if not (isinstance(start, int) and isinstance(end, int) and 0 <= start < end):
        raise ValueError("inicio y fin: posiciones del fragmento en el archivo")
    all_data = _read_all(root)
    items = all_data.setdefault(system_id, [])
    if len(items) >= MAX_PER_SYSTEM:
        raise ValueError(f"como mucho {MAX_PER_SYSTEM} anotaciones por sistema: resuelve o borra alguna")
    entry = {
        "id": secrets.token_hex(6),
        "archivo": file_rel,
        "tipo": kind,
        "cita": quote,
        "inicio": start,
        "fin": end,
        "nota": note,
        "estado": "abierta",
        "creada": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    items.append(entry)
    _write_all(all_data, root)
    return entry


def update_annotation(
    system_id: str,
    annotation_id: str,
    *,
    state: str | None = None,
    note: str | None = None,
    root: Path | None = None,
) -> dict:
    _ensure_exists(system_id, root)
    all_data = _read_all(root)
    for item in all_data.get(system_id, []):
        if item.get("id") == annotation_id:
            if state is not None:
                if state not in STATES:
                    raise ValueError(f"estado: uno de {', '.join(STATES)}")
                item["estado"] = state
            if note is not None:
                if len(note) > MAX_NOTE:
                    raise ValueError(f"nota: como mucho {MAX_NOTE} caracteres")
                item["nota"] = note.strip()
            _write_all(all_data, root)
            return item
    raise ValueError("esa anotaci\u00f3n ya no existe")


def delete_annotation(system_id: str, annotation_id: str, root: Path | None = None) -> dict:
    _ensure_exists(system_id, root)
    all_data = _read_all(root)
    before = all_data.get(system_id, [])
    all_data[system_id] = [item for item in before if item.get("id") != annotation_id]
    if len(all_data[system_id]) == len(before):
        raise ValueError("esa anotaci\u00f3n ya no existe")
    _write_all(all_data, root)
    return {"borrada": annotation_id}


def prompt_for_uxyn(annotations: list[dict]) -> str:
    """Build the uxyn prompt summarizing open notes and highlights."""
    open_items = [item for item in annotations if item.get("estado", "abierta") == "abierta"]
    if not open_items:
        return ""
    lines = []
    for item in open_items:
        quote = " ".join(str(item.get("cita") or "").split())
        quote = quote if len(quote) <= 300 else quote[:297] + "\u2026"
        if item.get("tipo") == "nota":
            lines.append(f"- {item.get('archivo')}: \u00ab{quote}\u00bb \u2192 nota: {item.get('nota')}")
        else:
            lines.append(f"- {item.get('archivo')}: \u00ab{quote}\u00bb (resaltado: revisa y mejora este fragmento)")
    return (
        "Revisa mis notas y resaltados de este sistema y \u00fasalos como gu\u00eda para mejorarlo. Para cada uno, cambia "
        "lo que pide la nota o mejora el fragmento resaltado, y a\u00f1ade lo que haga falta en otros archivos para que "
        "el sistema sea coherente. D\u00e9jalo todo en \u00abPor revisar\u00bb.\n\n" + "\n".join(lines)
    )


# 1.x compatibility aliases
ARCHIVO, TIPOS, ESTADOS = FILE_NAME, TYPES, STATES
MAX_CITA, MAX_NOTA, MAX_POR_SISTEMA = MAX_QUOTE, MAX_NOTE, MAX_PER_SYSTEM
_archivo, _leer_todo, _escribir_todo, _existe = _annotations_file, _read_all, _write_all, _ensure_exists
listar, crear, borrar, pedido_para_uxyn = list_annotations, create_annotation, delete_annotation, prompt_for_uxyn


def cambiar(pid: str, aid: str, *, estado: str | None = None, nota: str | None = None, raiz: Path | None = None) -> dict:
    return update_annotation(pid, aid, state=estado, note=nota, root=raiz)
