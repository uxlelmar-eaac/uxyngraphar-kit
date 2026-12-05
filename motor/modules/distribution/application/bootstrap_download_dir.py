#!/usr/bin/env python3
# One-line installer of uxyngraphar (stdlib only, Python 3.6 compatible).
#   Linux/macOS:  curl -fsSL https://github.com/uxlelmar-eaac/uxyngraphar-kit/releases/latest/download/instalar-uxyngraphar.py | python3 -
#   Windows:      irm https://github.com/uxlelmar-eaac/uxyngraphar-kit/releases/latest/download/instalar-uxyngraphar.py | py -
"""Bootstrap home directory helpers: author catalog rescue, version pruning, and home data backups."""

import json
import os
import shutil
import time


def author_catalog_dir(home, default=None):
    """Return the local author catalog directory (outside `versiones/` so upgrades never touch it)."""
    chosen = os.environ.get("UXYNGRAPHAR_CATALOGO", "") or os.environ.get("UXYNGRAPHAR_CATALOG", "")
    if not chosen:
        try:
            with open(os.path.join(home, "casa.json"), encoding="utf-8") as stream:
                data = json.load(stream)
        except (OSError, ValueError):
            data = {}
        value = data.get("catalogo_local") if isinstance(data, dict) else None
        chosen = value if isinstance(value, str) else ""
    if chosen:
        return os.path.abspath(os.path.expanduser(chosen))
    return default or os.path.join(home, CATALOGO_AUTOR)


def author_systems_in_versions(home):
    """Return `[(version, id, path)]` for user-authored systems found inside `versiones/*/sistemas-de-gobernanza/`."""
    root = os.path.join(home, "versiones")
    found = []  # type: list
    for version in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        cat_dir = os.path.join(root, version, "sistemas-de-gobernanza")
        if not os.path.isdir(cat_dir):
            continue
        hashes_path = os.path.join(root, version, ARCHIVOS)
        try:
            bundled = leer_huellas(hashes_path) if os.path.isfile(hashes_path) else {}
        except (OSError, ValueError):
            bundled = {}
        for system_id in sorted(os.listdir(cat_dir)):
            sys_path = os.path.join(cat_dir, system_id)
            manifest = (
                os.path.join(sys_path, "sistema.uxyn.json") if os.path.isfile(os.path.join(sys_path, "sistema.uxyn.json"))
                else os.path.join(sys_path, "sistema.json") if os.path.isfile(os.path.join(sys_path, "sistema.json")) else ""
            )
            if system_id.startswith(("_", ".", "!")) or not manifest:
                continue
            if "sistemas-de-gobernanza/{}/sistema.uxyn.json".format(system_id) in bundled:
                continue
            found.append((version, system_id, sys_path))
    return found


def _system_version(path):
    for filename in ("sistema.uxyn.json", "sistema.json"):
        try:
            with open(os.path.join(path, filename), encoding="utf-8") as stream:
                return tuple(int(part) for part in str(json.load(stream).get("version", "")).split("."))
        except (OSError, ValueError, AttributeError):
            continue
    return ()


def _free_path(path):
    target, counter = path, 1
    while os.path.exists(target):
        counter += 1
        target = "{}-{}".format(path, counter)
    return target


def rescue_catalog(home):
    """Move legacy author systems out of `versiones/` into `author_catalog_dir(home)` without data loss."""
    rescued = []  # type: list
    failures = []  # type: list
    found = author_systems_in_versions(home)
    if not found:
        return rescued, failures
    dest_root = author_catalog_dir(home)
    parked_root = os.path.join(home, "respaldos", "catalogo")
    for version, system_id, src_path in found:
        destination = os.path.join(dest_root, system_id)
        try:
            os.makedirs(dest_root, exist_ok=True)
            if not os.path.exists(destination):
                shutil.move(src_path, destination)
                rescued.append("{}: rescatado de versiones/{} a {}".format(system_id, version, destination))
                continue
            os.makedirs(parked_root, exist_ok=True)
            if _system_version(src_path) > _system_version(destination):
                other = _free_path(os.path.join(parked_root, system_id))
                shutil.move(destination, other)
                shutil.move(src_path, destination)
                rescued.append("{}: la copia de versiones/{} era más nueva; queda en {} (la anterior, en {})".format(system_id, version, destination, other))
            else:
                other = _free_path(os.path.join(parked_root, "{}-{}".format(system_id, version)))
                shutil.move(src_path, other)
                rescued.append("{}: ya estaba en {}; la copia de versiones/{} queda en {}".format(system_id, destination, version, other))
        except OSError as exc:
            failures.append("{}: no pude ponerlo a salvo desde versiones/{} ({})".format(system_id, version, exc))
    for item in rescued:
        decir("  Tu sistema " + item + ".", "paso")
    return rescued, failures


def prune_versions(home, protected):
    """Keep at most `VERSIONES_GUARDADAS` versions while never deleting protected or unrescued ones."""
    rescue_catalog(home)
    protected_set = set(ver for ver in protected if ver)
    protected_set |= set(ver for ver, _, _ in author_systems_in_versions(home))
    candidates = [ver for ver in versiones_guardadas(home) if ver not in protected_set]
    excess = max(0, len(candidates) + len(protected_set) - VERSIONES_GUARDADAS)
    for ver in candidates[:excess]:
        shutil.rmtree(os.path.join(home, "versiones", ver), ignore_errors=True)


def backup_home(home):
    """Copy `CASA_DATOS` files into `respaldos/casa-<timestamp>/` and prune old backups."""
    destination = os.path.join(home, "respaldos", "casa-" + time.strftime("%Y%m%d-%H%M%S"))
    counter = 1
    while os.path.exists(destination):
        counter += 1
        destination = destination.rsplit("~", 1)[0] + "~{}".format(counter)
    os.makedirs(destination)
    for name in CASA_DATOS:
        source = os.path.join(home, name)
        if os.path.isdir(source):
            shutil.copytree(source, os.path.join(destination, name))
        elif os.path.isfile(source):
            shutil.copy2(source, os.path.join(destination, name))
    escribir_atomico(os.path.join(destination, ".completo"), "\n")
    backups_root = os.path.dirname(destination)
    old_dirs = sorted(d for d in os.listdir(backups_root) if d.startswith("casa-"))
    for old_dir in old_dirs[:max(0, len(old_dirs) - RESPALDOS_CASA)]:
        shutil.rmtree(os.path.join(backups_root, old_dir), ignore_errors=True)
    return destination


def restore_home(home, backup_dir):
    """Restore `CASA_DATOS` files from a completed home backup directory."""
    if not backup_dir or not os.path.isfile(os.path.join(backup_dir, ".completo")):
        return False
    for name in CASA_DATOS:
        current = os.path.join(home, name)
        saved = os.path.join(backup_dir, name)
        if os.path.isdir(current):
            shutil.rmtree(current, ignore_errors=True)
        elif os.path.isfile(current):
            os.remove(current)
        if os.path.isdir(saved):
            shutil.copytree(saved, current)
        elif os.path.isfile(saved):
            shutil.copy2(saved, current)
    return True


# 1.x compatibility aliases
carpeta_catalogo_autor, sistemas_de_autor_en_versiones = author_catalog_dir, author_systems_in_versions
_version_sistema, _ruta_libre = _system_version, _free_path
rescatar_catalogo, podar_versiones, respaldar_casa, restaurar_casa = rescue_catalog, prune_versions, backup_home, restore_home

from .bootstrap_download import (  # noqa: E402, F401
    ARCHIVOS,
    CASA_DATOS,
    CATALOGO_AUTOR,
    RESPALDOS_CASA,
    VERSIONES_GUARDADAS,
    decir,
)
from .bootstrap_download_read import escribir_atomico, leer_huellas, versiones_guardadas  # noqa: E402, F401
