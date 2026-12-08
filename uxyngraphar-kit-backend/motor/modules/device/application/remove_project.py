"""Remove or unlink a project from the panel, backing up user-modified system files."""
from __future__ import annotations

import contextlib
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

import kit_home as home_mod
import specification as spec
import generate
import groups as groups_mod
import protections as protections
import projects as projects_mod
import repo
import connections
conexiones = connections
import uninstall
desinstalacion = uninstall
import integration
integracion = integration
import organization
organizacion = organization

base = spec.base


def _rel_path(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def _project_groups(path: str) -> tuple[list[str], list[str]]:
    """Return (groups containing path, groups that would drop below 2 members and be deleted)."""
    inside, disappearing = [], []
    for name, members in groups_mod.listar().items():
        if any(projects_mod.misma_carpeta(m, path) for m in members):
            inside.append(name)
            if len([m for m in members if not projects_mod.misma_carpeta(m, path)]) < 2:
                disappearing.append(name)
    return inside, disappearing


def build_plan(path: str) -> dict:
    """Preview everything `remove_project(path, remove_all=True)` would do without touching disk."""
    root = Path(str(path)).expanduser()
    exists = root.is_dir()
    root = root.resolve() if exists else root.absolute()
    inside, disappearing = _project_groups(str(root))
    out: dict = {
        "ruta": str(root), "nombre": root.name, "existe": exists,
        "registrado": projects_mod.registrado(str(root)),
        "grupos": inside, "grupos_que_desaparecen": disappearing, "con_uxyngraphar": False,
        "sistemas": [], "borrar": [], "editar": [], "respaldar": [], "ajenos": [], "conservar": [],
    }
    if not exists:
        return out
    out["con_uxyngraphar"] = (root / base.CARPETA_RAIZ).is_dir()
    systems_dir = root / base.CARPETA_SISTEMAS_DE_GOBERNANZA
    ids: set[str] = set()
    if systems_dir.is_dir():
        try:
            status = repo.estado(root)
        except Exception:  # noqa: BLE001
            status = []
        for item in status if isinstance(status, list) else []:
            sid = str(item.get("id", ""))
            report = item.get("informe") or {}
            ids.add(sid)
            altered = sorted({*report.get("alterados", []), *report.get("a\u00f1adidos", [])})
            out["sistemas"].append({"id": sid, "version": item.get("version", ""), "integro": bool(item.get("integro", True)), "modificados": altered})
            out["borrar"].append(f"{base.CARPETA_SISTEMAS_DE_GOBERNANZA}/{sid}/")
            out["respaldar"] += [f"{base.CARPETA_SISTEMAS_DE_GOBERNANZA}/{sid}/{a}" for a in altered if (systems_dir / sid / a).is_file()]
        for child in sorted(systems_dir.iterdir()):
            if child.name not in ids and not child.name.startswith("."):
                out["ajenos"].append(_rel_path(root, child) + ("/" if child.is_dir() else ""))
    for rel_file in (root / base.CARPETA_RAIZ / spec.INDICE, generate.ruta_flujo(root)):
        if rel_file.is_file():
            out["borrar"].append(_rel_path(root, rel_file))
    for name in (*generate.ARCHIVOS_AGENTE, *generate.OPCIONALES):
        fpath = root / name
        if fpath.is_file() and not fpath.is_symlink() and generate.INICIO in fpath.read_text(encoding="utf-8", errors="replace"):
            only_block = not generate.quitar_bloque(fpath.read_text(encoding="utf-8", errors="replace")).strip()
            (out["borrar"] if only_block else out["editar"]).append(name if only_block else f"{name} (solo el bloque de uxyngraphar)")
    for name in (protections.CLAUDE, *protections.EXCLUSIONES):
        if (root / name).is_file():
            out["editar"].append(f"{name} (solo las reglas de uxyngraphar; si no queda nada m\u00e1s, se borra)")
    import connections
    import integration

    try:
        integ_state = integracion.estado(root)
    except Exception:  # noqa: BLE001
        integ_state = {}
    if integ_state.get("workflow"):
        out["borrar"].append(integracion.WORKFLOW)
    if integ_state.get("precommit"):
        out["editar"].append("gancho pre-commit de git (solo el de uxyngraphar)")
    try:
        connected = conexiones.restos(root)
    except Exception:  # noqa: BLE001
        connected = []
    seen = " ".join(out["borrar"] + out["editar"])
    out["editar"] += [
        f"conexi\u00f3n de agente: {c}" for c in connected
        if not (c.startswith("bloque de uxyngraphar en ") and c.rsplit(" ", 1)[-1] in seen)
    ]
    work_dir = root / base.CARPETA_TRABAJO
    if work_dir.is_dir():
        if any(x.is_file() for x in work_dir.rglob("*")):
            out["conservar"].append(f"{base.CARPETA_TRABAJO}/ (tu trabajo con los sistemas)")
        else:
            out["borrar"].append(f"{base.CARPETA_TRABAJO}/ (solo carpetas vac\u00edas)")
    out["conservar"].append("tu c\u00f3digo y cualquier archivo que uxyngraphar no cre\u00f3")
    return out


def unlink_project(path: str) -> dict:
    """Remove project from panel list, organization folders, and groups without touching disk."""
    import organization

    inside, disappearing = _project_groups(path)
    all_groups = groups_mod.listar()
    for name in inside:
        if name in disappearing:
            all_groups.pop(name, None)
        else:
            all_groups[name] = [m for m in all_groups[name] if not projects_mod.misma_carpeta(m, path)]
    if inside:
        groups_mod._guardar(all_groups)
    projects_mod.quitar(path)
    organizacion.olvidar(path)
    return {"grupos_actualizados": [g for g in inside if g not in disappearing], "grupos_borrados": disappearing}


def _prune_empty(root: Path, ids: list[str]) -> None:
    """Remove empty uxyngraphar directories left behind after detaching systems."""
    work_dir = root / base.CARPETA_TRABAJO
    candidates: list[Path] = []
    for sid in ids:
        sys_work = work_dir / sid
        if sys_work.is_dir() and not sys_work.is_symlink():
            candidates += sorted((x for x in sys_work.rglob("*") if x.is_dir() and not x.is_symlink()), key=lambda x: len(x.parts), reverse=True)
            candidates.append(sys_work)
    candidates += [work_dir, root / base.CARPETA_SISTEMAS_DE_GOBERNANZA, root / base.CARPETA_RAIZ]
    for folder in candidates:
        if folder.is_dir() and not folder.is_symlink():
            with contextlib.suppress(OSError):
                folder.rmdir()


def remove_project(path: str, remove_all: bool = False) -> dict:
    """Unlink project (remove_all=False) or detach all uxyngraphar files first (remove_all=True)."""
    import uninstall

    info = build_plan(path)
    result: dict = {
        "ruta": info["ruta"], "nombre": info["nombre"], "todo": bool(remove_all), "existe": info["existe"],
        "hechos": [], "respaldo": "", "respaldados": [], "conservados": [], "restos": [],
    }
    if remove_all and info["existe"]:
        root = Path(info["ruta"])
        if info["respaldar"]:
            dest = home_mod.carpeta() / "respaldos" / "quitados" / f"{info['nombre']}-{datetime.now():%Y%m%d-%H%M%S}"
            for rel in info["respaldar"]:
                (dest / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(root / rel, dest / rel)
            result["respaldo"] = str(dest)
            result["respaldados"] = list(info["respaldar"])
        stash = Path(tempfile.mkdtemp(prefix="uxyngraphar-ajenos-", dir=str(home_mod.carpeta())))
        try:
            for rel in info["ajenos"]:
                shutil.move(str(root / rel.rstrip("/")), str(stash / Path(rel.rstrip("/")).name))
            try:
                res = desinstalacion.retirar_de_proyecto(str(root), False)
                result["hechos"] += res.get("hechos", [])
                result["restos"] = res.get("restos", [])
            finally:
                for rel in info["ajenos"]:
                    src = stash / Path(rel.rstrip("/")).name
                    if src.exists():
                        (root / rel.rstrip("/")).parent.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(src), str(root / rel.rstrip("/")))
                        result["conservados"].append(rel)
        finally:
            shutil.rmtree(stash, ignore_errors=True)
        _prune_empty(root, [x["id"] for x in info["sistemas"]])
    elif remove_all:
        result["hechos"].append("la carpeta ya no existe: solo se quita de la lista")
    result.update(unlink_project(info["ruta"]))
    result["hechos"].append("quitado de la lista del panel" if info["registrado"] else "no estaba en la lista del panel")
    return result


# 1.x compatibility aliases
casa, esp, generar, grupos, proyectos, protecciones = home_mod, spec, generate, groups_mod, projects_mod, protections
_rel, _grupos_de, plan, desvincular, _podar_vacias = _rel_path, _project_groups, build_plan, unlink_project, _prune_empty


def quitar(ruta: str, todo: bool = False) -> dict:
    return remove_project(ruta, remove_all=todo)
