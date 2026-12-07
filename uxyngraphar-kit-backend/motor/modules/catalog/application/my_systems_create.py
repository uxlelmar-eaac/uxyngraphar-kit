"""My Systems: folder operations, archiving, and trash management."""

from __future__ import annotations

import json
import secrets
import shutil
import time
from pathlib import Path

import catalog
import kit_home

base = catalog.base


def create_folder(name, parent=None, root: Path | None = None) -> dict:
    org = read_org(root)
    clean_name = _validate_folder_name(name)
    if parent:
        _find_folder(org, parent)
    _check_duplicate_sibling(org, clean_name, parent or None)
    org["carpetas"].append({"id": "c-" + secrets.token_hex(4), "nombre": clean_name, "padre": parent or None})
    return _save_org(root, org)


def rename_folder(folder_id, name, root: Path | None = None) -> dict:
    org = read_org(root)
    folder = _find_folder(org, folder_id)
    clean_name = _validate_folder_name(name)
    _check_duplicate_sibling(org, clean_name, folder["padre"], except_id=folder_id)
    folder["nombre"] = clean_name
    return _save_org(root, org)


def move_folder(folder_id, parent=None, before=None, root: Path | None = None) -> dict:
    """Move a folder inside `parent` (None = root) and optionally before sibling `before`."""
    org = read_org(root)
    folder = _find_folder(org, folder_id)
    if parent:
        _find_folder(org, parent)
        if parent == folder_id or parent in _descendant_ids(org, folder_id):
            raise ValueError("una carpeta no puede ir dentro de sí misma")
    _check_duplicate_sibling(org, folder["nombre"], parent or None, except_id=folder_id)
    folder["padre"] = parent or None
    rest = [item for item in org["carpetas"] if item["id"] != folder_id]
    idx = next((i for i, item in enumerate(rest) if item["id"] == before), len(rest)) if before else len(rest)
    org["carpetas"] = rest[:idx] + [folder] + rest[idx:]
    return _save_org(root, org)


def folder_contents(folder_id, root: Path | None = None) -> dict:
    """Return nested subfolder count and system ids contained inside `folder_id`."""
    org = read_org(root)
    _find_folder(org, folder_id)
    all_ids = {folder_id} | _descendant_ids(org, folder_id)
    return {"carpetas": len(all_ids) - 1, "sistemas": sorted(sid for sid, meta in org["sistemas"].items() if meta["carpeta"] in all_ids)}


def delete_folder(folder_id, confirm: bool = False, root: Path | None = None) -> dict:
    """Delete a folder and its subfolders; contained systems move to root without being deleted."""
    inside = folder_contents(folder_id, root)
    if (inside["sistemas"] or inside["carpetas"]) and not confirm:
        raise ValueError(
            f"la carpeta tiene {len(inside['sistemas'])} sistema(s) y {inside['carpetas']} subcarpeta(s): "
            "confírmalo (los sistemas pasan a la raíz; no se borra ninguno)"
        )
    org = read_org(root)
    all_ids = {folder_id} | _descendant_ids(org, folder_id)
    org["carpetas"] = [folder for folder in org["carpetas"] if folder["id"] not in all_ids]
    for system_id in [sid for sid, meta in org["sistemas"].items() if meta["carpeta"] in all_ids]:
        del org["sistemas"][system_id]
    return _save_org(root, org)


def move_systems(ids: list, folder=None, before=None, root: Path | None = None) -> dict:
    """Move systems into `folder` (None = root) and optionally before `before`."""
    org = read_org(root)
    existing = _my_system_ids(root)
    if folder:
        _find_folder(org, folder)
    clean_ids = list(dict.fromkeys(str(item) for item in ids))
    if not clean_ids:
        raise ValueError("no hay sistemas que mover")
    for system_id in clean_ids:
        if system_id not in existing:
            raise FileNotFoundError(f"«{system_id}» no está entre tus sistemas (catálogo, borradores web, papelera)")
        if folder:
            org["sistemas"][system_id] = {"carpeta": folder}
        else:
            org["sistemas"].pop(system_id, None)
    order = org["orden"] + sorted(item for item in existing if item not in org["orden"])
    order = [item for item in order if item not in clean_ids]
    if before and before in order:
        idx = order.index(before)
    else:
        same_folder = [i for i, sid in enumerate(order) if (org["sistemas"].get(sid) or {}).get("carpeta") == (folder or None)]
        idx = same_folder[-1] + 1 if same_folder else len(order)
    org["orden"] = order[:idx] + clean_ids + order[idx:]
    return _save_org(root, org)


def tree_lines(root: Path | None = None) -> list[str]:
    """Render indented folder/system tree lines for CLI output."""
    data = view(root)
    lines: list[str] = []

    def render(parent, depth: int) -> None:
        for folder in [f for f in data["carpetas"] if f["padre"] == parent]:
            lines.append(f"{'  ' * depth}{folder['nombre']}/")
            render(folder["id"], depth + 1)
        for item in [s for s in data["sistemas"] if s["carpeta"] == parent]:
            status = {"web": "solo en la web", "papelera": "en la papelera"}.get(
                item["estado"], "valida" if not item["errores"] else f"{len(item['errores'])} error(es)"
            ) + (", archivado" if item["archivado"] else "")
            lines.append(f"{'  ' * depth}- {item['id']}  {item['version']}  {item['titulo']}  ({status})")

    render(None, 0)
    return lines


def archived_ids() -> list[str]:
    """Return system ids archived locally in `archivados.json` (hides from Workshop without deleting)."""
    data = kit_home.leer_json(ARCHIVED_FILE, {})
    ids = data.get("ids", []) if isinstance(data, dict) else []
    return sorted({item for item in ids if isinstance(item, str) and ARCHIVABLE_ID.match(item) and len(item) <= 80})


def set_archived(ids: list, archive: bool = True) -> list[str]:
    """Archive or unarchive the given system ids and return the updated sorted list."""
    clean_ids = [str(item).strip() for item in ids]
    if not clean_ids:
        raise ValueError("no hay sistemas que archivar")
    for item in clean_ids:
        if not ARCHIVABLE_ID.match(item) or len(item) > 80:
            raise ValueError(f"id no válido «{item}»")
    current = set(archived_ids())
    updated = sorted(current | set(clean_ids)) if archive else sorted(current - set(clean_ids))
    kit_home.escribir_json(ARCHIVED_FILE, {"formato": 1, "ids": updated})
    return updated


def trash_dir() -> Path:
    return kit_home.carpeta() / TRASH_DIR_NAME


def installed_in_projects(system_id: str) -> list[str]:
    """Return names of registered projects that currently have `system_id` installed."""
    import projects
    try:
        return [
            proj.get("nombre") or proj.get("ruta", "")
            for proj in projects.resumenes()
            if proj.get("existe") and system_id in (proj.get("sistemas") or [])
        ]
    except Exception:  # noqa: BLE001 - unreadable project never blocks deletion
        return []


def delete_warnings(system_id: str, root: Path | None = None) -> dict:
    """Return pre-delete impact info (projects where the system is installed)."""
    catalog.system_dir(system_id, root)
    return {"id": system_id, "proyectos": installed_in_projects(system_id)}


def trash_systems(ids: list, root: Path | None = None) -> list[dict]:
    """Move systems into local trash (recoverable via `restore_from_trash`)."""
    org = read_org(root)
    clean_ids = list(dict.fromkeys(str(item) for item in ids))
    if not clean_ids:
        raise ValueError("no hay sistemas que eliminar")
    sources = [(sid, catalog.system_dir(sid, root)) for sid in clean_ids]
    folder_names = {folder["id"]: folder["nombre"] for folder in org["carpetas"]}
    done = []
    for system_id, src_dir in sources:
        manifest = base.leer_manifiesto(src_dir)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        entry_name, counter = f"{stamp}-{system_id}", 1
        while (trash_dir() / entry_name).exists():
            counter += 1
            entry_name = f"{stamp}-{system_id}-{counter}"
        dest_dir = trash_dir() / entry_name
        dest_dir.mkdir(parents=True)
        folder_id = (org["sistemas"].get(system_id) or {}).get("carpeta")
        siblings = [sid for sid in org["orden"] if (org["sistemas"].get(sid) or {}).get("carpeta") == folder_id]
        next_id = siblings[siblings.index(system_id) + 1] if system_id in siblings and siblings.index(system_id) + 1 < len(siblings) else None
        meta = {
            "formato": 1, "id": system_id, "titulo": manifest.get("titulo", system_id), "version": manifest.get("version", ""),
            "familia": manifest.get("familia", ""), "eliminado": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "catalogo": str(catalog.catalog_dir(root)), "carpeta": folder_id,
            "nombre_carpeta": folder_names.get(folder_id), "siguiente": next_id,
        }
        try:
            shutil.move(str(src_dir), str(dest_dir / system_id))
        except BaseException:
            shutil.rmtree(dest_dir, ignore_errors=True)
            raise
        (dest_dir / TRASH_META_FILE).write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        done.append({"entrada": entry_name, "id": system_id, "titulo": meta["titulo"]})
    _save_org(root, org)
    return done


def _trash_entry_path(name) -> Path:
    entry_name = str(name or "")
    if not VALID_TRASH_ENTRY.match(entry_name):
        raise ValueError(f"no hay nada en la papelera con el nombre «{entry_name}»")
    entry_path = trash_dir() / entry_name
    if not (entry_path / TRASH_META_FILE).is_file():
        raise FileNotFoundError(f"no hay nada en la papelera con el nombre «{entry_name}»")
    return entry_path


def list_trash(root: Path | None = None) -> list[dict]:
    """Return trash entries newest-first, annotated with `choca` if the id already exists locally."""
    root_trash = trash_dir()
    existing = set(_local_ids(root)) if catalog.catalog_dir(root).is_dir() else set()
    items = []
    for entry_dir in sorted(root_trash.iterdir(), reverse=True) if root_trash.is_dir() else []:
        try:
            meta = json.loads((entry_dir / TRASH_META_FILE).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(meta, dict) and (entry_dir / str(meta.get("id"))).is_dir():
            items.append({**meta, "entrada": entry_dir.name, "choca": meta.get("id") in existing})
    return items


def resolve_trash_entry(value: str, root: Path | None = None) -> str:
    """Resolve a trash entry name directly or by most recent entry for a system id."""
    if VALID_TRASH_ENTRY.match(str(value or "")) and (trash_dir() / str(value) / TRASH_META_FILE).is_file():
        return str(value)
    for item in list_trash(root):
        if item["id"] == value:
            return item["entrada"]
    raise FileNotFoundError(f"no hay nada en la papelera con el nombre o id «{value}» (uxyngraphar papelera)")


def restore_from_trash(name, root: Path | None = None) -> dict:
    """Restore a trashed system back into the local catalog and its previous folder if it still exists."""
    entry_dir = _trash_entry_path(name)
    meta = json.loads((entry_dir / TRASH_META_FILE).read_text(encoding="utf-8"))
    system_id = str(meta["id"])
    destination = catalog.catalog_dir(root) / system_id
    if destination.exists():
        raise FileExistsError(f"ya hay un sistema «{system_id}» en el catálogo: cámbiale el nombre o elimínalo antes de restaurar este")
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(entry_dir / system_id), str(destination))
    shutil.rmtree(entry_dir, ignore_errors=True)
    org = read_org(root)
    folder_id = meta.get("carpeta") if any(f["id"] == meta.get("carpeta") for f in org["carpetas"]) else None
    next_id = meta.get("siguiente")
    if next_id not in org["orden"] or (org["sistemas"].get(next_id) or {}).get("carpeta") != folder_id:
        next_id = None
    if folder_id or next_id:
        move_systems([system_id], folder_id, before=next_id, root=root)
    return {"id": system_id, "titulo": meta.get("titulo", system_id), "carpeta": meta.get("nombre_carpeta") if folder_id else None}


def empty_trash(name=None) -> int:
    """Permanently delete a single trash entry or the entire trash; return count removed."""
    if name:
        shutil.rmtree(_trash_entry_path(name))
        return 1
    root_trash = trash_dir()
    entries = [d for d in root_trash.iterdir() if d.is_dir() and VALID_TRASH_ENTRY.match(d.name)] if root_trash.is_dir() else []
    for entry_dir in entries:
        shutil.rmtree(entry_dir)
    return len(entries)


# 1.x compatibility aliases
arbol, archivados, carpeta_papelera = tree_lines, archived_ids, trash_dir
instalado_en, avisos_eliminar, eliminar = installed_in_projects, delete_warnings, trash_systems
_entrada, papelera, resolver_entrada, restaurar, vaciar = _trash_entry_path, list_trash, resolve_trash_entry, restore_from_trash, empty_trash


def crear_carpeta(nombre, padre=None, raiz: Path | None = None) -> dict:
    return create_folder(nombre, parent=padre, root=raiz)


def renombrar_carpeta(cid, nombre, raiz: Path | None = None) -> dict:
    return rename_folder(cid, nombre, root=raiz)


def contenido_carpeta(cid, raiz: Path | None = None) -> dict:
    return folder_contents(cid, root=raiz)


def mover_carpeta(cid, padre=None, antes=None, raiz: Path | None = None) -> dict:
    return move_folder(cid, parent=padre, before=antes, root=raiz)


def borrar_carpeta(cid, confirmar: bool = False, raiz: Path | None = None) -> dict:
    return delete_folder(cid, confirm=confirmar, root=raiz)


def mover(ids: list, carpeta=None, antes=None, raiz: Path | None = None) -> dict:
    return move_systems(ids, folder=carpeta, before=antes, root=raiz)


def archivar(ids: list, archivar: bool = True) -> list[str]:
    return set_archived(ids, archive=archivar)


from .my_systems import (  # noqa: E402, F401
    ARCHIVABLE_ID,
    ARCHIVED_FILE,
    TRASH_DIR_NAME,
    TRASH_META_FILE,
    VALID_TRASH_ENTRY,
    _check_duplicate_sibling,
    _descendant_ids,
    _find_folder,
    _local_ids,
    _my_system_ids,
    _save_org,
    _validate_folder_name,
    read_org,
    view,
)

