"""My Systems: organize and manage governance systems authored locally.

Single source for Workshop and My Systems (`vista()`): combines local catalog systems, remote web
drafts, trash entries, and archived systems. Organization (nested folders and manual order) lives
in `.organizacion.json` inside the catalog directory without moving system folders on disk.
Management operations (trash, restore, empty, duplicate, rename) never mutate the remote server.
"""

from __future__ import annotations

import json  # noqa: F401
import os  # noqa: F401
import re
import secrets  # noqa: F401
import shutil
import tempfile  # noqa: F401
import time  # noqa: F401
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


def _replace_texts(folder: Path, replacements: list[tuple[str, str]]) -> None:
    for file_path in sorted(folder.rglob("*")):
        rel_path = file_path.relative_to(folder).as_posix()
        if (
            not file_path.is_file()
            or file_path.suffix.lower() not in TEXT_EXTENSIONS
            or rel_path.startswith("scripts/uxyn/")
            or base.IGNORAR.search(rel_path)
        ):
            continue
        try:
            content = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        updated = content
        for old_text, new_text in replacements:
            if old_text and old_text != new_text:
                updated = updated.replace(old_text, new_text)
        if updated != content:
            file_path.write_text(updated, encoding="utf-8")


def _naming_errors(root: Path | None) -> dict[str, list[str]]:
    return {
        system_id: errors
        for system_id, (errors, _) in naming.revisar_catalogo(catalog._systems(root)).items()  # noqa: SLF001
    }


def _validate_new_identity(
    new_id: str,
    title: str,
    root: Path | None,
    except_id: str | None = None,
) -> None:
    errors = naming.problemas_id(new_id) + naming.problemas_titulo(new_id, title)
    others = [item for item in _ids(root) if item != except_id]
    if new_id in others or (catalog.catalog_dir(root) / new_id).exists():
        errors.append(f"ya hay un sistema «{new_id}» en el catálogo")
    errors += [
        f"id «{new_id}»: choca con «{other}» (uno es prefijo del otro)"
        for other in others
        if other != new_id and (other.startswith(new_id + "-") or new_id.startswith(other + "-"))
    ]
    if errors:
        raise ValueError("; ".join(errors))


def _copy_system(
    source_dir: Path,
    new_id: str,
    title: str,
    root: Path | None,
    keep_phrases: bool,
) -> dict:
    """Copy `source_dir` into the catalog as `new_id`, updating texts, manifest, prefixes, and blocks.
    Rolls back the copy if it introduces new catalog naming conflicts."""
    manifest = base.leer_manifiesto(source_dir)
    old_id, old_title = manifest["id"], manifest.get("titulo", "")
    errors_before = _naming_errors(root)
    dest_dir = catalog.catalog_dir(root) / new_id
    shutil.copytree(source_dir, dest_dir, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", base.INTEGRIDAD))
    try:
        _replace_texts(
            dest_dir,
            [(old_title, title), (old_id, new_id), (old_id.replace("-", " "), new_id.replace("-", " "))],
        )
        new_manifest = base.leer_manifiesto(dest_dir)
        changed_phrases = [
            phrase for phrase in new_manifest.get("activacion") or [] if phrase not in (manifest.get("activacion") or [])
        ]
        kept_phrases = [
            phrase for phrase in new_manifest.get("activacion") or [] if phrase in (manifest.get("activacion") or [])
        ]
        own_phrases = [new_id, new_id.replace("-", " ")]
        extra_phrases = changed_phrases + (kept_phrases if keep_phrases else [])
        new_manifest["activacion"] = list(dict.fromkeys(own_phrases + [p for p in extra_phrases if p not in own_phrases]))
        removed_phrases = [phrase for phrase in kept_phrases if phrase not in new_manifest["activacion"]]
        new_manifest["id"], new_manifest["titulo"] = new_id, title
        used_prefixes = {
            card.get("prefijo")
            for other_id, (_, other_manifest) in catalog._systems(root).items()  # noqa: SLF001
            if other_id not in (new_id, old_id if keep_phrases else None)
            for card in other_manifest.get("fichas", {}).values()
        }
        if not keep_phrases:
            for card in new_manifest.get("fichas", {}).values():
                card["prefijo"] = naming.proponer_prefijo(new_id, used_prefixes)
                used_prefixes.add(card["prefijo"])
        catalog._write_manifest(dest_dir, new_manifest)  # noqa: SLF001
        entry.update_entry(dest_dir)
        errors_after = _naming_errors(root)
        introduced = [
            f"{other_id}: {err}"
            for other_id, errs in errors_after.items()
            for err in errs
            if other_id != new_id and err not in errors_before.get(other_id, [])
        ]
        own_before = len(errors_before.get(old_id, []))
        if len(errors_after.get(new_id, [])) > own_before:
            introduced += [f"{new_id}: {err}" for err in errors_after[new_id]]
        if introduced:
            raise ValueError("no se puede con ese nombre: " + "; ".join(introduced))
    except BaseException:
        shutil.rmtree(dest_dir, ignore_errors=True)
        raise
    return {
        "id": new_id,
        "titulo": title,
        "frases_quitadas": removed_phrases,
        "prefijos": {card_type: card["prefijo"] for card_type, card in new_manifest.get("fichas", {}).items()},
    }


def duplicate_system(system_id: str, new_id: str, title: str, root: Path | None = None) -> dict:
    """Copy a system under a new id and title (new card prefixes; colliding activation phrases removed)."""
    source_dir = catalog.system_dir(system_id, root)
    new_id, title = str(new_id).strip(), " ".join(str(title).split())
    _validate_new_identity(new_id, title, root)
    result = _copy_system(source_dir, new_id, title, root, keep_phrases=False)
    org = leer(root)
    folder_id = (org["sistemas"].get(system_id) or {}).get("carpeta")
    order = org["orden"] + sorted(item for item in _ids(root) if item not in org["orden"])
    next_id = order[order.index(system_id) + 1] if system_id in order and order.index(system_id) + 1 < len(order) else None
    mover([new_id], folder_id, antes=next_id if next_id != new_id else None, raiz=root)
    return result


def rename_system(
    system_id: str,
    title: str,
    new_id: str | None = None,
    root: Path | None = None,
) -> dict:
    """Rename a system's title and optionally its id (moving the previous id safely to trash)."""
    source_dir = catalog.system_dir(system_id, root)
    title = " ".join(str(title).split())
    new_id = str(new_id or system_id).strip()
    manifest = base.leer_manifiesto(source_dir)
    if new_id == system_id:
        errors = naming.problemas_titulo(system_id, title)
        if errors:
            raise ValueError("; ".join(errors) + ". El título sigue al id: para otro nombre, cambia también el id")
        _replace_texts(source_dir, [(manifest.get("titulo", ""), title)])
        manifest = base.leer_manifiesto(source_dir)
        manifest["titulo"] = title
        catalog._write_manifest(source_dir, manifest)  # noqa: SLF001
        entry.update_entry(source_dir)
        return {"id": system_id, "titulo": title, "anterior": None}
    _validate_new_identity(new_id, title, root, except_id=system_id)
    org = leer(root)
    folder_id = (org["sistemas"].get(system_id) or {}).get("carpeta")
    next_id = next((item for item in org["orden"][org["orden"].index(system_id) + 1:]), None) if system_id in org["orden"] else None
    (trashed,) = eliminar([system_id], root)
    try:
        result = _copy_system(carpeta_papelera() / trashed["entrada"] / system_id, new_id, title, root, keep_phrases=True)
    except BaseException:
        restaurar(trashed["entrada"], root)
        raise
    mover([new_id], folder_id, antes=next_id, raiz=root)
    return {**result, "anterior": {"id": system_id, "entrada": trashed["entrada"]}}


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
_reemplazar_textos = _replace_texts
_errores_nombres = _naming_errors
_comprobar_nuevo = _validate_new_identity
_copiar = _copy_system


def duplicar(pid: str, nuevo_id: str, titulo: str, raiz: Path | None = None) -> dict:
    return duplicate_system(pid, nuevo_id, titulo, root=raiz)


def renombrar(pid: str, titulo: str, nuevo_id: str | None = None, raiz: Path | None = None) -> dict:
    return rename_system(pid, titulo, new_id=nuevo_id, root=raiz)


from .my_systems import _guardar, _ids, leer  # noqa: E402, F401
from .my_systems_create import carpeta_papelera, eliminar, mover, restaurar  # noqa: E402, F401

