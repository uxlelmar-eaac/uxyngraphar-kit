"""Reusable saved governance flows (`flujos/<id>.json` in uxyngraphar home)."""
from __future__ import annotations

import re
import time
import unicodedata
from pathlib import Path

import kit_home as home_mod
import specification as spec
import fuentes as sources_mod
import generate
import repo
import remote
remoto = remote

FOLDER = "flujos"
FORMAT = 1


def _flows_dir() -> Path:
    return home_mod.carpeta() / FOLDER


def _slugify(name: str) -> str:
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-")[:60] or "flujo"


def _flow_path(flow_id: str) -> Path:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", str(flow_id or "")):
        raise ValueError(f"flujo guardado no v\u00e1lido: \u00ab{flow_id}\u00bb")
    return _flows_dir() / f"{flow_id}.json"


def _free_id(name: str, own_id: str | None = None) -> str:
    base_id, idx = _slugify(name), 1
    fid = base_id
    while _flow_path(fid).exists() and fid != own_id:
        idx += 1
        fid = f"{base_id}-{idx}"
    return fid


def validate(data: dict) -> list[str]:
    errors = []
    if not isinstance(data, dict):
        return ["el flujo guardado debe ser un objeto JSON"]
    if not str(data.get("nombre") or "").strip():
        errors.append("ponle un nombre al flujo")
    systems = data.get("sistemas")
    if not isinstance(systems, list) or not all(isinstance(p, str) for p in systems):
        return errors + ["sistemas: lista de ids"]
    missing = sorted(set(systems) - set(sources_mod.versiones()))
    if missing:
        errors.append("sistemas que no est\u00e1n en el cat\u00e1logo: " + ", ".join(missing))
    errors += [
        err.replace("sistema no instalado", "sistema que no est\u00e1 en el flujo")
        for err in spec.validar_flujo(data.get("flujo"), set(systems))
    ]
    return errors


def _normalize_flow(data: dict) -> dict:
    flow = {**spec.FLUJO_INICIAL, **(data.get("flujo") or {})}
    return {
        "formato": FORMAT,
        "nombre": str(data.get("nombre", "")).strip(),
        "descripcion": str(data.get("descripcion") or "").strip(),
        "sistemas": list(dict.fromkeys(data.get("sistemas") or [])),
        "flujo": flow,
        "actualizado": time.strftime("%Y-%m-%d %H:%M"),
    }


def list_flows() -> list[dict]:
    folder = _flows_dir()
    out = []
    for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        try:
            out.append({"id": path.stem, **home_mod.leer_json(f"{FOLDER}/{path.name}", {})})
        except TypeError:
            continue
    return sorted(out, key=lambda f: (str(f.get("nombre", "")).lower(), f["id"]))


def read_flow(flow_id: str) -> dict:
    path = _flow_path(flow_id)
    if not path.is_file():
        raise FileNotFoundError(f"no existe el flujo guardado \u00ab{flow_id}\u00bb")
    return {"id": flow_id, **home_mod.leer_json(f"{FOLDER}/{path.name}", {})}


def save_flow(data: dict) -> str:
    """Create or replace a saved flow and return its id."""
    cleaned = _normalize_flow(data)
    errors = validate(cleaned)
    if errors:
        raise ValueError("; ".join(errors))
    own_id = data.get("id") or None
    if own_id:
        _flow_path(own_id)
    fid = own_id or _free_id(cleaned["nombre"])
    home_mod.escribir_json(f"{FOLDER}/{fid}.json", cleaned)
    return fid


def from_project(root: Path, name: str, description: str = "") -> str:
    """Save a project's installed systems and flujo.uxyn.json as a reusable flow."""
    systems = [m["id"] for m in generate.instalados(root)]
    flow = generate.leer_flujo(root) if generate.ruta_flujo(root).is_file() else dict(spec.FLUJO_INICIAL)
    return save_flow({"nombre": name, "descripcion": description, "sistemas": systems, "flujo": flow})


def apply_flow(flow_id: str, roots: list[str]) -> list[dict]:
    """Install missing systems and apply the saved flow across each project root."""
    data = leer(flow_id)
    results = []
    for raw in roots:
        row = {"ruta": raw, "instalados": [], "error": ""}
        try:
            root = Path(raw).resolve()
            if not root.is_dir():
                raise FileNotFoundError("la carpeta del proyecto no existe")
            missing = [sid for sid in data["sistemas"] if not repo.carpeta_instalada(root, sid).exists()]
            if missing:
                row["instalados"] = repo.instalar(root, missing)
            else:
                generate.regenerar(root)
            errors = generate.guardar_flujo(root, {**spec.FLUJO_INICIAL, **data["flujo"]})
            if errors:
                raise ValueError("; ".join(errors))
        except (ValueError, FileNotFoundError, FileExistsError) as exc:
            row["error"] = str(exc)
        except Exception as exc:  # noqa: BLE001
            row["error"] = f"{type(exc).__name__}: {exc}"
        results.append(row)
    return results


def duplicate_flow(flow_id: str) -> str:
    data = leer(flow_id)
    data.pop("id")
    data["nombre"] = f"{data.get('nombre', flow_id)} (copia)"
    return save_flow(data)


def delete_flow(flow_id: str) -> None:
    path = _flow_path(flow_id)
    if not path.is_file():
        raise FileNotFoundError(f"no existe el flujo guardado \u00ab{flow_id}\u00bb")
    path.unlink()


def export_flow(flow_id: str) -> dict:
    data = leer(flow_id)
    data.pop("id")
    return data


def import_flow(data: dict) -> str:
    if not isinstance(data, dict):
        raise ValueError("el archivo no es un flujo guardado")
    return save_flow({k: v for k, v in data.items() if k != "id"})


def for_publish(flow_id: str) -> dict:
    """Build marketplace publish payload, ensuring every referenced system is published."""
    import remote

    data = leer(flow_id)
    available = remoto.versiones_disponibles()
    refs, missing = [], []
    for sid in data.get("sistemas") or []:
        info = available.get(sid)
        if info and info.get("editor"):
            refs.append({"editor": info["editor"], "id": sid})
        else:
            missing.append(sid)
    if missing:
        raise ValueError("para publicar un flujo, sus sistemas deben estar publicados en el Mercado; faltan: " + ", ".join(missing))
    if not refs:
        raise ValueError("el flujo no tiene sistemas")
    return {
        "slug": flow_id, "nombre": data.get("nombre") or flow_id, "descripcion": data.get("descripcion") or "",
        "sistemas": refs, "flujo": {**spec.FLUJO_INICIAL, **(data.get("flujo") or {})},
    }


def publish_flow(flow_id: str, dry_run: bool = False) -> dict:
    import remote

    body = for_publish(flow_id)
    if dry_run:
        return {"vista_previa": body, "publicado": False}
    if not remoto.token():
        raise PermissionError("sin sesi\u00f3n: uxyngraphar iniciar-sesion")
    status, res = remoto._pedir_json("/me/flujos", body, con_sesion=True)  # noqa: SLF001
    if status == 404:
        raise remoto.SinServidor("este servidor a\u00fan no tiene el Mercado de flujos (hace falta el servidor 1.1.0)")
    if status >= 400:
        raise remoto.SinServidor(remoto._mensaje(res, f"el servidor respondi\u00f3 HTTP {status}"))  # noqa: SLF001
    return {"vista_previa": body, "publicado": True, **(res if isinstance(res, dict) else {})}


def fetch_flow(ref: str) -> str:
    """Fetch a marketplace flow (editor/slug) and its referenced systems."""
    import remote

    match = re.fullmatch(r"([a-z0-9]+(?:-[a-z0-9]+)*)/([a-z0-9]+(?:-[a-z0-9]+)*)", str(ref or "").strip())
    if not match:
        raise ValueError(f"flujo inv\u00e1lido \u00ab{ref}\u00bb (usa editor/flujo, p. ej. \u00abana/mi-flujo\u00bb)")
    data = remoto._json(f"/flujos/{match.group(1)}/{match.group(2)}")  # noqa: SLF001
    ids = []
    for item in data.get("sistemas") or []:
        remoto.traer(f"{item['editor']}/{item['id']}")
        ids.append(item["id"])
    return save_flow({
        "nombre": data.get("nombre") or match.group(2), "descripcion": data.get("descripcion") or "",
        "sistemas": ids, "flujo": data.get("flujo") or {},
    })


# 1.x compatibility aliases
casa, fuentes, esp, generar = home_mod, sources_mod, spec, generate
CARPETA, FORMATO = FOLDER, FORMAT
_carpeta, _slug, _ruta, _id_libre = _flows_dir, _slugify, _flow_path, _free_id
validar, _limpio, listar, leer, guardar = validate, _normalize_flow, list_flows, read_flow, save_flow
desde_proyecto, aplicar, duplicar, borrar = from_project, apply_flow, duplicate_flow, delete_flow
exportar, importar, para_publicar, traer = export_flow, import_flow, for_publish, fetch_flow


def publicar(fid: str, simular: bool = False) -> dict:
    return publish_flow(fid, dry_run=simular)
