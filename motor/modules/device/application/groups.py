"""Project groups (M-18): manage multi-repo systems together (update, verify, apply flow).

Stored in `grupos.json` inside uxyngraphar home, separate from `proyectos.json`.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import casa as home_mod
import flujos_guardados as saved_flows
import fuentes as sources_mod
import generar as generate
import proyectos as projects_mod
import repo

FILE_NAME = "grupos.json"
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")
CONTRACTS_SYSTEM = "contratos-entre-repositorios"


def list_groups() -> dict[str, list[str]]:
    data = home_mod.leer_json(FILE_NAME, {})
    groups = data.get("grupos", {}) if isinstance(data, dict) else {}
    return {name: [str(p) for p in paths if isinstance(p, str)] for name, paths in groups.items() if isinstance(paths, list)}


def _write_groups(groups: dict[str, list[str]]) -> None:
    home_mod.escribir_json(FILE_NAME, {"formato": 1, "grupos": dict(sorted(groups.items()))})


def members(name: str) -> list[str]:
    groups = list_groups()
    if name not in groups:
        raise FileNotFoundError(f"no existe el grupo \u00ab{name}\u00bb")
    return groups[name]


def save_group(name: str, paths: list[str]) -> list[str]:
    """Create or replace a group; every member must already be in registered projects."""
    if not NAME_RE.match(str(name or "")):
        raise ValueError("nombre del grupo: min\u00fasculas, d\u00edgitos y guiones (p. ej. \u00abuxyngraphar\u00bb)")
    registered = projects_mod.listar()
    cleaned = []
    for raw in paths:
        path = str(Path(str(raw)).expanduser().resolve())
        if not projects_mod.registrado(path, registered):
            raise ValueError(f"{path} no est\u00e1 en \u00abMis proyectos\u00bb: a\u00f1\u00e1delo antes de agruparlo")
        cleaned.append(path)
    if len(set(cleaned)) < 2:
        raise ValueError("un grupo necesita al menos dos proyectos distintos")
    _write_groups({**list_groups(), name: list(dict.fromkeys(cleaned))})
    return cleaned


def delete_group(name: str) -> None:
    groups = list_groups()
    if groups.pop(name, None) is None:
        raise FileNotFoundError(f"no existe el grupo \u00ab{name}\u00bb")
    _write_groups(groups)


def _per_member(name: str, action) -> list[dict]:
    out = []
    for path in members(name):
        row = {"ruta": path, "nombre": Path(path).name, "error": ""}
        try:
            row.update(action(Path(path)))
        except Exception as exc:  # noqa: BLE001
            row["error"] = f"{type(exc).__name__}: {exc}" if not isinstance(exc, (ValueError, FileNotFoundError)) else str(exc)
        out.append(row)
    return out


def update_group(name: str) -> list[dict]:
    """Update or repair governance systems across all repos in the group."""
    return _per_member(name, lambda root: {"actualizados": repo.actualizar(root)})


def apply_flow(name: str, flow_id: str) -> list[dict]:
    return saved_flows.aplicar(flow_id, members(name))


def _compare_contracts(root: Path, others: list[str]) -> dict:
    script = repo.carpeta_instalada(root, CONTRACTS_SYSTEM) / "scripts" / "contratos.py"
    if not script.is_file():
        return {"contratos": "no instalado"}
    peer_paths = [str(Path(o).resolve()) for o in others]
    proc = subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(script), "comparar", *peer_paths],
        cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace",
        stdin=subprocess.DEVNULL, timeout=repo.SEGUNDOS_VERIFICAR,
    )
    return {"contratos": "alineados" if proc.returncode == 0 else "divergentes", "contratos_salida": (proc.stdout + proc.stderr).strip()}


def verify_group(name: str, jobs: int = 4) -> list[dict]:
    """Verify every repo in the group and compare cross-repo contracts when installed."""
    all_members = members(name)

    def run_member(root: Path) -> dict:
        results = repo.verificar(root, trabajos=jobs)
        data = {"resultados": results, "codigo": repo.codigo_verificacion(results)}
        data.update(_compare_contracts(root, [o for o in all_members if Path(o).resolve() != root.resolve()]))
        if data.get("contratos") == "divergentes":
            data["codigo"] = max(data["codigo"], 1)
        return data

    return _per_member(name, run_member)


def matrix(name: str) -> dict:
    """Build repo x system status matrix for the group view."""
    versions = sources_mod.versiones()
    rows = []
    systems: set[str] = set()
    for path in members(name):
        root = Path(path)
        cells = {}
        if root.is_dir():
            for entry in repo.estado(root, versiones=versions):
                cells[entry["id"]] = {
                    "version": entry["version"], "catalogo": entry["catalogo"],
                    "integro": entry["integro"], "actualizable": entry["actualizable"],
                }
                systems.add(entry["id"])
        rows.append({
            "ruta": path, "nombre": root.name, "existe": root.is_dir(),
            "sistemas": cells, "flujo": generate.ruta_flujo(root).is_file(),
        })
    return {"grupo": name, "sistemas": sorted(systems), "repos": rows}


# 1.x compatibility aliases
casa, fuentes, flujos_guardados, generar, proyectos = home_mod, sources_mod, saved_flows, generate, projects_mod
ARCHIVO, NOMBRE, CONTRATOS = FILE_NAME, NAME_RE, CONTRACTS_SYSTEM
listar, _guardar, miembros, guardar, borrar = list_groups, _write_groups, members, save_group, delete_group
_por_miembro, actualizar, aplicar_flujo = _per_member, update_group, apply_flow
_comparar_contratos, matriz = _compare_contracts, matrix


def verificar(nombre: str, trabajos: int = 4) -> list[dict]:
    return verify_group(nombre, jobs=trabajos)
