"""Registered local projects (`proyectos.json`), folder browser, and summary cards."""
from __future__ import annotations

import os
from pathlib import Path

import kit_home as home_mod
import specification as spec
import fuentes as sources_mod
import generate
import repo

FILE_NAME = "proyectos.json"
IGNORED_DIRS = {"node_modules", "vendor", "dist", "build", "target", "venv", ".venv", "__pycache__"}
MAX_RESULTS = 200

base = spec.base


def list_projects() -> list[str]:
    data = home_mod.leer_json(FILE_NAME, {})
    paths = data.get("proyectos", []) if isinstance(data, dict) else []
    return [str(p) for p in paths if isinstance(p, str)]


def _save_projects(paths: list[str]) -> None:
    home_mod.escribir_json(FILE_NAME, {"proyectos": sorted(dict.fromkeys(paths), key=lambda p: Path(p).name.lower())})


def _normalize_path(path: str) -> str:
    target = Path(str(path or "")).expanduser()
    if not str(path or "").strip() or not target.is_dir():
        raise ValueError(f"no existe la carpeta \u00ab{path}\u00bb")
    return str(target.resolve())


def add_projects(paths: list[str], *, integration: bool | None = None) -> list[str]:
    """Register project folders and optionally install CI/pre-commit integrity hooks."""
    added = [_normalize_path(p) for p in paths]
    _save_projects(list_projects() + added)
    if integration is None:
        integration = os.environ.get("UXYNGRAPHAR_SIN_INTEGRACION", "").strip() not in ("1", "true", "si", "s\u00ed")
    if integration:
        import integration as integ

        for path in added:
            root = Path(path)
            if not _is_git_repo(root):
                continue
            for kind in integ.TIPOS:
                try:
                    integ.agregar(root, kind)
                except (ValueError, FileExistsError, OSError):
                    pass
    return added


def same_folder(path_a: str, path_b: str) -> bool:
    """Return True when two paths resolve to the same folder across symlinks/case."""
    def canonical(raw: str) -> str:
        return os.path.normcase(str(Path(raw).expanduser().resolve()))

    return canonical(path_a) == canonical(path_b)


def is_registered(path: str, registered: list[str] | None = None) -> bool:
    return any(same_folder(r, path) for r in (list_projects() if registered is None else registered))


def remove_project(path: str) -> None:
    """Unregister a project from the panel list without modifying files on disk."""
    _save_projects([r for r in list_projects() if not same_folder(r, path)])


def _is_git_repo(folder: Path) -> bool:
    return (folder / ".git").exists()


def _has_uxyngraphar(folder: Path) -> bool:
    base.migrar_carpeta_raiz(folder)
    return (folder / base.CARPETA_RAIZ).is_dir()


def list_folders(path: str | None = None) -> dict:
    """List visible subfolders of `path` (default: user home) for the panel directory picker."""
    current = Path(path).expanduser() if path else Path.home()
    if not current.is_dir():
        raise ValueError(f"no existe la carpeta \u00ab{path}\u00bb")
    current = current.resolve()
    children = []
    try:
        entries = sorted(os.scandir(current), key=lambda e: e.name.lower())
    except PermissionError:
        entries = []
    for entry in entries:
        if entry.name.startswith(".") or not entry.is_dir(follow_symlinks=False):
            continue
        folder = Path(entry.path)
        try:
            children.append({"nombre": entry.name, "ruta": str(folder), "repo": _is_git_repo(folder), "uxyngraphar": _has_uxyngraphar(folder)})
        except PermissionError:
            continue
    parent = str(current.parent) if current.parent != current else None
    return {"ruta": str(current), "padre": parent, "inicio": str(Path.home()), "repo": _is_git_repo(current), "carpetas": children}


def search_repos(path: str, depth: int = 4) -> list[dict]:
    """Find git repos under `path` up to `depth`, skipping hidden and dependency folders."""
    root = Path(_normalize_path(path))
    registered = list_projects()
    found: list[dict] = []

    def walk(folder: Path, level: int) -> None:
        if len(found) >= MAX_RESULTS:
            return
        if _is_git_repo(folder):
            found.append({
                "ruta": str(folder), "nombre": folder.name,
                "registrado": is_registered(str(folder), registered),
                "uxyngraphar": _has_uxyngraphar(folder),
            })
            return
        if level >= depth:
            return
        try:
            subdirs = sorted(
                e.path for e in os.scandir(folder)
                if e.is_dir(follow_symlinks=False) and not e.name.startswith(".") and e.name not in IGNORED_DIRS
            )
        except PermissionError:
            return
        for subdir in subdirs:
            walk(Path(subdir), level + 1)

    walk(root, 0)
    return found


def project_summary(path: str, versions: dict[str, str] | None = None) -> dict:
    """Return panel overview for one project: systems, updates, integrity, and flow mode."""
    folder = Path(path)
    data = {
        "ruta": path, "nombre": folder.name, "grupo": folder.parent.name, "existe": folder.is_dir(),
        "sistemas": [], "actualizables": 0, "alterados": 0, "modo": None,
    }
    if not data["existe"]:
        return data
    rows = repo.estado(folder, versiones=versions)
    data["sistemas"] = [r["id"] for r in rows]
    data["actualizables"] = sum(1 for r in rows if r["actualizable"])
    data["alterados"] = sum(1 for r in rows if not r["integro"])
    if generate.ruta_flujo(folder).is_file():
        try:
            data["modo"] = generate.leer_flujo(folder).get("modo")
        except ValueError:
            data["modo"] = None
    return data


def list_summaries() -> list[dict]:
    """Return summary dict for every registered project, isolating per-project read errors."""
    versions = sources_mod.versiones()
    out = []
    for path in list_projects():
        try:
            out.append(resumen(path, versions))
        except Exception as exc:  # noqa: BLE001
            out.append({
                "ruta": path, "nombre": Path(path).name, "grupo": Path(path).parent.name, "existe": Path(path).is_dir(),
                "sistemas": [], "actualizables": 0, "alterados": 0, "modo": None,
                "error": f"{type(exc).__name__}: {exc}",
            })
    return out


# 1.x compatibility aliases
casa, kit_home, fuentes, esp, generar = home_mod, home_mod, sources_mod, spec, generate
ARCHIVO, IGNORAR, MAX_BUSQUEDA = FILE_NAME, IGNORED_DIRS, MAX_RESULTS
listar, _guardar, _normalizar = list_projects, _save_projects, _normalize_path
misma_carpeta, registrado, quitar = same_folder, is_registered, remove_project
_es_repo, _tiene_uxyngraphar, carpetas, resumenes = _is_git_repo, _has_uxyngraphar, list_folders, list_summaries


def agregar(rutas: list[str], *, integracion: bool | None = None) -> list[str]:
    return add_projects(rutas, integration=integracion)


def buscar(ruta: str, profundidad: int = 4) -> list[dict]:
    return search_repos(ruta, depth=profundidad)


def resumen(ruta: str, versiones: dict[str, str] | None = None) -> dict:
    return project_summary(ruta, versions=versiones)
