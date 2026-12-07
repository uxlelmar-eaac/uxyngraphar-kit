"""My Systems: organize and manage locally authored governance systems.

Single source for Workshop and My Systems (`view()`): combines local catalog systems, remembered
web drafts, trash entries, and archived systems. Organization lives in `.organizacion.json` inside
the catalog folder without moving system directories on disk.
"""
from __future__ import annotations

import json
import os
import re
import secrets  # noqa: F401
import shutil  # noqa: F401
import tempfile
import time
from pathlib import Path

import catalog
import entry
import kit_home
import naming

base = catalog.base
ORG_FILE = ".organizacion.json"
TRASH_DIR_NAME = "papelera"
TRASH_META_FILE = "papelera.json"
MAX_NAME_LENGTH = 40
TEXT_EXTENSIONS = {".md", ".json", ".py", ".txt", ".yml", ".yaml", ".toml", ".csv"}
VALID_TRASH_ENTRY = re.compile(r"^\d{8}-\d{6}-[a-z]+(?:-[a-z]+)*(?:-\d+)?$")


def _org_path(root: Path | None) -> Path:
    return catalog.catalog_dir(root) / ORG_FILE


def _empty_org() -> dict:
    return {"formato": 1, "carpetas": [], "sistemas": {}, "orden": []}


def _write_org(root: Path | None, org: dict) -> None:
    path = _org_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".organizacion-", suffix=".tmp", dir=path.parent)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        json.dump(org, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    os.replace(tmp, path)


def _sanitize_org(data, known_ids: list[str]) -> dict:
    """Normalize organization data by removing duplicate/cyclic folders and unknown system ids."""
    org = _empty_org()
    if not isinstance(data, dict):
        data = {}
    seen: set[str] = set()
    raw_folders = [folder for folder in data.get("carpetas") or [] if isinstance(folder, dict)]
    for folder in raw_folders:
        folder_id = folder.get("id")
        name = " ".join(str(folder.get("nombre") or "").split())[:MAX_NAME_LENGTH]
        if isinstance(folder_id, str) and folder_id not in seen and name:
            seen.add(folder_id)
            parent = folder.get("padre") if isinstance(folder.get("padre"), str) else None
            org["carpetas"].append({"id": folder_id, "nombre": name, "padre": parent})
    parents = {folder["id"]: folder["padre"] for folder in org["carpetas"]}
    for folder in org["carpetas"]:
        if folder["padre"] not in parents:
            folder["padre"] = None
            continue
        # Break any parent cycle by promoting the folder back to root.
        current, visited = folder["padre"], {folder["id"]}
        while current is not None:
            if current in visited:
                folder["padre"] = None
                break
            visited.add(current)
            current = parents.get(current)
        parents[folder["id"]] = folder["padre"]
    existing = set(known_ids)
    for system_id, meta in (data.get("sistemas") or {}).items():
        if system_id in existing and isinstance(meta, dict) and meta.get("carpeta") in seen:
            org["sistemas"][system_id] = {"carpeta": meta["carpeta"]}
    org["orden"] = [item for item in dict.fromkeys(data.get("orden") or []) if isinstance(item, str) and item in existing]
    return org


def _local_ids(root: Path | None) -> list[str]:
    """Return local catalog system ids present on disk."""
    return list(catalog._systems(root))  # noqa: SLF001


def _my_system_ids(root: Path | None) -> list[str]:
    """All ids that My Systems can organize: local catalog, cached web drafts, trash, and archived."""
    ids = dict.fromkeys(_local_ids(root))
    for draft in _cached_web_drafts():
        ids.setdefault(str(draft.get("slug")), None)
    for item in papelera(root):
        ids.setdefault(str(item.get("id")), None)
    for archived_id in archivados():
        ids.setdefault(archived_id, None)
    return [item for item in ids if item and ARCHIVABLE_ID.match(item)]


def read_org(root: Path | None = None) -> dict:
    """Return cleaned saved organization (pruning stale entries on disk if needed)."""
    path = _org_path(root)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    org = _sanitize_org(data, _my_system_ids(root))
    if path.is_file() and data != org:
        _write_org(root, org)
    return org


def _save_org(root: Path | None, org: dict) -> dict:
    org = _sanitize_org(org, _my_system_ids(root))
    _write_org(root, org)
    return org


WEB_DRAFTS_FILE = "borradores-web.json"


def _cached_web_drafts() -> list[dict]:
    """Return the last web drafts list fetched for the active remote server."""
    import remote
    data = kit_home.leer_json(WEB_DRAFTS_FILE, {})
    rows = (data.get(remote.servidor() or "") or {}).get("borradores", []) if isinstance(data, dict) else []
    return [row for row in rows if isinstance(row, dict) and isinstance(row.get("slug"), str) and ARCHIVABLE_ID.match(row["slug"])]


def web_drafts() -> tuple[list[dict], str]:
    """Return `(drafts, status)` where status is `al_dia`, `recordados`, or `sin_sesion`."""
    import creator
    import remote
    try:
        rows = creator.borradores()
    except PermissionError:
        return [], "sin_sesion"
    except (remote.SinServidor, remote.NoEncontrado, OSError, ValueError):
        return _cached_web_drafts(), "recordados"
    cleaned = [
        {
            "slug": row["slug"],
            "titulo": str(row.get("titulo") or row["slug"]),
            "publicado": bool(row.get("version_publicada") or row.get("publicado")),
        }
        for row in rows
        if isinstance(row, dict) and isinstance(row.get("slug"), str) and ARCHIVABLE_ID.match(row["slug"])
    ]
    data = kit_home.leer_json(WEB_DRAFTS_FILE, {})
    data = data if isinstance(data, dict) else {}
    data[remote.servidor() or ""] = {"cuando": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "borradores": cleaned}
    kit_home.escribir_json(WEB_DRAFTS_FILE, data)
    return cleaned, "al_dia"


def _installed_by_system() -> dict[str, list[str]]:
    """Map system id -> list of registered project names where it is installed (lightweight read)."""
    import generate
    import projects
    result: dict[str, list[str]] = {}
    for repo_path in projects.listar():
        folder = Path(repo_path)
        if not folder.is_dir():
            continue
        try:
            for manifest in generate.instalados(folder):
                result.setdefault(str(manifest.get("id")), []).append(folder.name)
        except (OSError, ValueError):
            continue
    return result


def _is_implemented(system_id: str, root: Path | None) -> bool | None:
    """Return whether the system passes the `implementado` gate, or None if evaluation fails."""
    try:
        import implemented
        return bool(implemented.evaluar(catalog.system_dir(system_id, root))["implementado"])
    except Exception:  # noqa: BLE001 - badge must never break listing
        return None


def view(root: Path | None = None, include_web: bool = True) -> dict:
    """Return folders, order, and all systems for both Workshop and My Systems views."""
    org = read_org(root)
    positions = {system_id: idx for idx, system_id in enumerate(org["orden"])}
    web_list, web_status = web_drafts() if include_web else (_cached_web_drafts(), "recordados")
    by_web = {draft["slug"]: draft for draft in web_list}
    hidden = set(archivados())
    installed = _installed_by_system()
    systems: list[dict] = []

    def add_item(system_id: str, state: str, **fields) -> None:
        draft = by_web.get(system_id)
        systems.append({
            "id": system_id,
            "titulo": fields.get("titulo") or (draft or {}).get("titulo") or system_id,
            "descripcion": fields.get("descripcion", ""),
            "familia": fields.get("familia", ""),
            "version": fields.get("version", ""),
            "errores": fields.get("errores", []),
            "avisos": fields.get("avisos", []),
            "estado": state,
            "local": state == "local",
            "web": draft is not None,
            "publicado": bool(draft and draft.get("publicado")),
            "archivado": system_id in hidden,
            "instalado": installed.get(system_id, []),
            "entrada": fields.get("entrada"),
            "implementado": fields.get("implementado"),
            "carpeta": (org["sistemas"].get(system_id) or {}).get("carpeta"),
        })

    seen: set[str] = set()
    for manifest in catalog.list_systems(root):
        seen.add(manifest["id"])
        add_item(
            manifest["id"], "local",
            titulo=manifest.get("titulo"), descripcion=manifest.get("descripcion", ""),
            familia=manifest.get("familia", ""), version=manifest.get("version", ""),
            errores=manifest.get("errores", []), avisos=manifest.get("avisos", []),
            implementado=_is_implemented(manifest["id"], root),
        )
    for item in papelera(root):
        if item["id"] not in seen:
            seen.add(item["id"])
            add_item(
                item["id"], "papelera",
                titulo=item.get("titulo"), familia=item.get("familia", ""),
                version=item.get("version", ""), entrada=item["entrada"],
            )
    for draft in web_list:
        if draft["slug"] not in seen:
            seen.add(draft["slug"])
            add_item(draft["slug"], "web")
    systems.sort(key=lambda item: (positions.get(item["id"], len(positions)), item["titulo"].lower()))
    return {
        "carpetas": org["carpetas"], "orden": [item["id"] for item in systems], "sistemas": systems,
        "archivados": sorted(hidden), "catalogo": str(catalog.catalog_dir(root)),
        "papelera": len(papelera(root)), "web": web_status,
    }


def _find_folder(org: dict, folder_id) -> dict:
    for folder in org["carpetas"]:
        if folder["id"] == folder_id:
            return folder
    raise FileNotFoundError("esa carpeta ya no existe; recarga la página")


def _validate_folder_name(value) -> str:
    name = " ".join(str(value or "").split())
    if not name:
        raise ValueError("falta el nombre de la carpeta")
    if len(name) > MAX_NAME_LENGTH:
        raise ValueError(f"el nombre de la carpeta es demasiado largo (máximo {MAX_NAME_LENGTH} caracteres)")
    return name


def _check_duplicate_sibling(org: dict, name: str, parent, except_id=None) -> None:
    if any(f["nombre"].lower() == name.lower() and f["padre"] == parent and f["id"] != except_id for f in org["carpetas"]):
        raise FileExistsError(f"ya hay una carpeta «{name}» ahí")


def _descendant_ids(org: dict, folder_id: str) -> set[str]:
    result, pending = set(), [folder_id]
    while pending:
        current = pending.pop()
        for folder in org["carpetas"]:
            if folder["padre"] == current and folder["id"] not in result:
                result.add(folder["id"])
                pending.append(folder["id"])
    return result


ARCHIVED_FILE = "archivados.json"
ARCHIVABLE_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

# 1.x compatibility aliases
casa = kit_home
catalogo = catalog
entrada = entry
nomenclatura = naming
ARCHIVO = ORG_FILE
PAPELERA = TRASH_DIR_NAME
META = TRASH_META_FILE
MAX_NOMBRE = MAX_NAME_LENGTH
TEXTOS = TEXT_EXTENSIONS
ENTRADA_VALIDA = VALID_TRASH_ENTRY
BORRADORES_WEB = WEB_DRAFTS_FILE
ARCHIVADOS = ARCHIVED_FILE
ID_ARCHIVABLE = ARCHIVABLE_ID
_archivo = _org_path
_vacia = _empty_org
_escribir = _write_org
_limpia = _sanitize_org
_ids = _local_ids
_ids_mios = _my_system_ids
leer = read_org
_guardar = _save_org
_borradores_recordados = _cached_web_drafts
borradores_web = web_drafts
_instalados_por_sistema = _installed_by_system
_implementado = _is_implemented
_carpeta = _find_folder
_nombre = _validate_folder_name
_descendientes = _descendant_ids


def _hermana_repetida(org: dict, nombre: str, padre, salvo=None) -> None:
    _check_duplicate_sibling(org, nombre, padre, except_id=salvo)


def vista(raiz: Path | None = None, con_web: bool = True) -> dict:
    return view(root=raiz, include_web=con_web)


from .my_systems_create import crear_carpeta, renombrar_carpeta, mover_carpeta, contenido_carpeta, borrar_carpeta, mover, arbol, archivados, archivar, carpeta_papelera, instalado_en, avisos_eliminar, eliminar, _entrada, papelera, resolver_entrada, restaurar, vaciar  # noqa: E402, F401
from .my_systems_replace import _reemplazar_textos, _errores_nombres, _comprobar_nuevo, _copiar, duplicar, renombrar  # noqa: E402, F401

