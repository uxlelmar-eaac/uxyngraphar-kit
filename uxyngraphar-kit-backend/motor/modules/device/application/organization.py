"""Panel project organization: folders, tags, and manual drag-and-drop ordering (`organizacion.json`)."""
from __future__ import annotations

import re
import secrets

import kit_home as home_mod
import projects as projects_mod

FILE_NAME = "organizacion.json"
COLORS = (
    "oro", "ambar", "naranja", "coral", "rojo", "rosa",
    "magenta", "morado", "violeta", "azul", "celeste", "cian",
    "turquesa", "verde", "lima", "oliva", "arena", "gris",
)
_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
MAX_NAME = 40


def _empty_org() -> dict:
    return {"formato": 1, "carpetas": [], "etiquetas": [], "proyectos": {}, "orden": []}


def _clean_name(value, label: str) -> str:
    name = " ".join(str(value or "").split())
    if not name:
        raise ValueError(f"falta el nombre de la {label}")
    if len(name) > MAX_NAME:
        raise ValueError(f"el nombre de la {label} es demasiado largo (m\u00e1ximo {MAX_NAME} caracteres)")
    return name


def _is_valid_color(color: str) -> bool:
    return color in COLORS or bool(_HEX_RE.match(color))


def _validate_color(value, default: str = "oro") -> str:
    color = str(value or default).strip().lower()
    if not _is_valid_color(color):
        raise ValueError(f"color desconocido \u00ab{color}\u00bb: usa uno predefinido o formato #RRGGBB")
    return color


def read_org() -> dict:
    """Read and sanitize saved project organization (deduplicating folders, tags, and order)."""
    data = home_mod.leer_json(FILE_NAME, {})
    if not isinstance(data, dict):
        data = {}
    org = _empty_org()
    seen_folders: set[str] = set()
    for folder in data.get("carpetas") or []:
        if isinstance(folder, dict) and isinstance(folder.get("id"), str) and folder["id"] not in seen_folders and str(folder.get("nombre") or "").strip():
            seen_folders.add(folder["id"])
            col = str(folder.get("color") or "").strip().lower()
            org["carpetas"].append({
                "id": folder["id"], "nombre": str(folder["nombre"]).strip()[:MAX_NAME],
                "color": col if _is_valid_color(col) else "oro",
            })
    seen_tags: set[str] = set()
    for tag in data.get("etiquetas") or []:
        name = str(tag.get("nombre") or "").strip() if isinstance(tag, dict) else ""
        if name and name.lower() not in seen_tags:
            seen_tags.add(name.lower())
            col = str(tag.get("color") or "").strip().lower()
            org["etiquetas"].append({"nombre": name[:MAX_NAME], "color": col if _is_valid_color(col) else "gris"})
    valid_tags = {t["nombre"] for t in org["etiquetas"]}
    for path, entry in (data.get("proyectos") or {}).items():
        if not isinstance(entry, dict):
            continue
        folder_id = entry.get("carpeta") if entry.get("carpeta") in seen_folders else None
        tags = [t for t in dict.fromkeys(entry.get("etiquetas") or []) if t in valid_tags]
        if folder_id or tags:
            org["proyectos"][str(path)] = {"carpeta": folder_id, "etiquetas": tags}
    org["orden"] = [str(p) for p in dict.fromkeys(data.get("orden") or []) if isinstance(p, str)]
    return org


def _save_org(org: dict) -> dict:
    registered = set(projects_mod.listar())
    org["proyectos"] = {p: v for p, v in org["proyectos"].items() if p in registered and (v.get("carpeta") or v.get("etiquetas"))}
    org["orden"] = [p for p in org["orden"] if p in registered]
    home_mod.escribir_json(FILE_NAME, org)
    return org


def _resolve_project(path) -> str:
    """Resolve `path` to its exact stored spelling in registered projects."""
    registered = projects_mod.listar()
    text = str(path or "")
    if text in registered:
        return text
    for item in registered:
        if text and projects_mod.misma_carpeta(item, text):
            return item
    raise ValueError(f"{text or 'esa carpeta'} no est\u00e1 en \u00abMis proyectos\u00bb")


def _project_entry(org: dict, path: str) -> dict:
    return org["proyectos"].setdefault(path, {"carpeta": None, "etiquetas": []})


def _find_folder(org: dict, folder_id) -> dict:
    for folder in org["carpetas"]:
        if folder["id"] == folder_id:
            return folder
    raise FileNotFoundError("esa carpeta ya no existe; recarga la p\u00e1gina")


def _find_tag(org: dict, name) -> dict:
    target = str(name or "").strip().lower()
    for tag in org["etiquetas"]:
        if tag["nombre"].lower() == target:
            return tag
    raise FileNotFoundError(f"no existe la etiqueta \u00ab{name}\u00bb")


def create_folder(name, color=None) -> dict:
    org = read_org()
    clean = _clean_name(name, "carpeta")
    if any(c["nombre"].lower() == clean.lower() for c in org["carpetas"]):
        raise FileExistsError(f"ya tienes una carpeta \u00ab{clean}\u00bb")
    org["carpetas"].append({"id": "c-" + secrets.token_hex(4), "nombre": clean, "color": _validate_color(color)})
    return _save_org(org)


def update_folder(folder_id, name=None, color=None) -> dict:
    org = read_org()
    folder = _find_folder(org, folder_id)
    if name is not None:
        clean = _clean_name(name, "carpeta")
        if any(c["nombre"].lower() == clean.lower() and c["id"] != folder_id for c in org["carpetas"]):
            raise FileExistsError(f"ya tienes una carpeta \u00ab{clean}\u00bb")
        folder["nombre"] = clean
    if color is not None:
        folder["color"] = _validate_color(color)
    return _save_org(org)


def delete_folder(folder_id) -> dict:
    """Delete a folder; its projects become ungrouped without leaving the project list."""
    org = read_org()
    _find_folder(org, folder_id)
    org["carpetas"] = [c for c in org["carpetas"] if c["id"] != folder_id]
    for entry in org["proyectos"].values():
        if entry.get("carpeta") == folder_id:
            entry["carpeta"] = None
    return _save_org(org)


def order_folders(ids: list) -> dict:
    org = read_org()
    pos = {fid: idx for idx, fid in enumerate(ids)}
    org["carpetas"].sort(key=lambda c: pos.get(c["id"], len(pos)))
    return _save_org(org)


def move_projects(paths: list, folder_id=None, before=None) -> dict:
    """Move projects into `folder_id` (or root if None), optionally placed before `before`."""
    org = read_org()
    if folder_id:
        _find_folder(org, folder_id)
    cleaned = list(dict.fromkeys(_resolve_project(p) for p in paths))
    if not cleaned:
        raise ValueError("no hay proyectos que mover")
    for path in cleaned:
        _project_entry(org, path)["carpeta"] = folder_id or None
    registered = projects_mod.listar()
    order = org["orden"] + [p for p in registered if p not in org["orden"]]
    order = [p for p in order if p not in cleaned]
    target = _resolve_project(before) if before else None
    if target and target in order:
        idx = order.index(target)
    else:
        in_folder = [i for i, p in enumerate(order) if (org["proyectos"].get(p) or {}).get("carpeta") == (folder_id or None)]
        idx = in_folder[-1] + 1 if in_folder else len(order)
    org["orden"] = order[:idx] + cleaned + order[idx:]
    return _save_org(org)


def create_tag(name, color=None) -> dict:
    org = read_org()
    clean = _clean_name(name, "etiqueta")
    if any(t["nombre"].lower() == clean.lower() for t in org["etiquetas"]):
        raise FileExistsError(f"ya tienes una etiqueta \u00ab{clean}\u00bb")
    org["etiquetas"].append({"nombre": clean, "color": _validate_color(color, COLORS[len(org["etiquetas"]) % len(COLORS)])})
    return _save_org(org)


def update_tag(name, new_name=None, color=None) -> dict:
    org = read_org()
    tag = _find_tag(org, name)
    if new_name is not None:
        clean = _clean_name(new_name, "etiqueta")
        if any(t["nombre"].lower() == clean.lower() and t is not tag for t in org["etiquetas"]):
            raise FileExistsError(f"ya tienes una etiqueta \u00ab{clean}\u00bb")
        old_name, tag["nombre"] = tag["nombre"], clean
        for entry in org["proyectos"].values():
            entry["etiquetas"] = [clean if t == old_name else t for t in entry.get("etiquetas", [])]
    if color is not None:
        tag["color"] = _validate_color(color)
    return _save_org(org)


def delete_tag(name) -> dict:
    org = read_org()
    old_name = _find_tag(org, name)["nombre"]
    org["etiquetas"] = [t for t in org["etiquetas"] if t["nombre"] != old_name]
    for entry in org["proyectos"].values():
        entry["etiquetas"] = [t for t in entry.get("etiquetas", []) if t != old_name]
    return _save_org(org)


def tag_projects(paths: list, name, attach: bool = True) -> dict:
    """Attach (creating if needed) or detach a tag across multiple projects."""
    org = read_org()
    try:
        resolved = _find_tag(org, name)["nombre"]
    except FileNotFoundError:
        if not attach:
            raise
        org = create_tag(name)
        resolved = org["etiquetas"][-1]["nombre"]
    for path in dict.fromkeys(_resolve_project(p) for p in paths):
        entry = _project_entry(org, path)
        entry["etiquetas"] = [t for t in entry["etiquetas"] if t != resolved] + ([resolved] if attach else [])
    return _save_org(org)


def set_project_tags(path, names: list) -> dict:
    """Replace a project's tag list with `names`, creating missing tags automatically."""
    org = read_org()
    existing = {t["nombre"].lower(): t["nombre"] for t in org["etiquetas"]}
    for item in names:
        if str(item).strip().lower() not in existing:
            org = create_tag(item)
            existing = {t["nombre"].lower(): t["nombre"] for t in org["etiquetas"]}
    _project_entry(org, _resolve_project(path))["etiquetas"] = list(dict.fromkeys(existing[str(n).strip().lower()] for n in names))
    return _save_org(org)


def forget_project(path: str) -> None:
    """Drop folder/tag/order metadata for a removed project."""
    org = read_org()
    org["proyectos"] = {p: v for p, v in org["proyectos"].items() if not projects_mod.misma_carpeta(p, path)}
    org["orden"] = [p for p in org["orden"] if not projects_mod.misma_carpeta(p, path)]
    home_mod.escribir_json(FILE_NAME, org)


# 1.x compatibility aliases
casa, proyectos = home_mod, projects_mod
ARCHIVO, COLORES, MAX_NOMBRE = FILE_NAME, COLORS, MAX_NAME
_vacia, _texto, _es_color_valido, _color = _empty_org, _clean_name, _is_valid_color, _validate_color
leer, _guardar, _ruta, _proyecto = read_org, _save_org, _resolve_project, _project_entry
_buscar_carpeta, _buscar_etiqueta = _find_folder, _find_tag
crear_carpeta, borrar_carpeta, ordenar_carpetas = create_folder, delete_folder, order_folders
crear_etiqueta, borrar_etiqueta, poner_etiquetas, olvidar = create_tag, delete_tag, set_project_tags, forget_project


def cambiar_carpeta(cid, nombre=None, color=None) -> dict:
    return update_folder(cid, name=nombre, color=color)


def mover(rutas: list, carpeta=None, antes=None) -> dict:
    return move_projects(rutas, folder_id=carpeta, before=antes)


def cambiar_etiqueta(nombre, nuevo=None, color=None) -> dict:
    return update_tag(nombre, new_name=nuevo, color=color)


def etiquetar(rutas: list, nombre, poner: bool = True) -> dict:
    return tag_projects(rutas, nombre, attach=poner)
