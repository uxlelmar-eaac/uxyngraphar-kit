"""Governance systems in a target repo: install, update, remove, repair, and verify.

Never touches `.uxyngraphar/trabajo/<id>/` unless explicitly requested.
"""

from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

import generate
import protections
import sources
import specification as spec
import transaction

base = spec.base
VERIFY_TIMEOUT_SECONDS = 300
TIMEOUT_EXIT_CODE = 124


def _force_writable(func, path, _exc):
    target = Path(path)
    for candidate in (target, target.parent):
        try:
            os.chmod(candidate, stat.S_IRWXU)
        except OSError:
            pass
    func(path)


def remove_tree(path: Path) -> None:
    """Delete a tree; installed systems are often read-only so chmod before unlink."""
    root = Path(path)
    if not root.exists():
        return
    for dirpath, dirnames, filenames in os.walk(root, topdown=False):
        for name in filenames:
            file_path = Path(dirpath) / name
            try:
                file_path.chmod(stat.S_IRWXU)
            except OSError:
                pass
            try:
                file_path.unlink()
            except OSError:
                pass
        for name in dirnames:
            dir_path = Path(dirpath) / name
            try:
                dir_path.chmod(stat.S_IRWXU)
            except OSError:
                pass
            try:
                dir_path.rmdir()
            except OSError:
                pass
    try:
        root.chmod(stat.S_IRWXU)
    except OSError:
        pass
    if sys.version_info >= (3, 12):
        shutil.rmtree(root, onexc=_force_writable)
    else:
        shutil.rmtree(root, onerror=_force_writable)


def make_read_only(folder: Path) -> None:
    for path in Path(folder).rglob("*"):
        if path.is_file():
            path.chmod(stat.S_IREAD | (stat.S_IXUSR if path.suffix == ".py" else 0) | stat.S_IRGRP | stat.S_IROTH)


def installed_dir(app_root: Path, system_id: str) -> Path:
    return Path(app_root) / base.CARPETA_SISTEMAS_DE_GOBERNANZA / system_id


def _place_system(app_root: Path, system_id: str, cat: Path | None) -> Path:
    """Build from catalog and atomically replace `.uxyngraphar/sistemas-de-gobernanza/<id>/`."""
    systems_dir = Path(app_root) / base.CARPETA_SISTEMAS_DE_GOBERNANZA
    systems_dir.mkdir(parents=True, exist_ok=True)
    target = systems_dir / system_id
    with tempfile.TemporaryDirectory(dir=systems_dir, prefix=".construyendo-") as tmp:
        built = sources.construir(system_id, Path(tmp), cat)
        previous = systems_dir / f".{system_id}.anterior"
        remove_tree(previous)
        if target.exists():
            target.rename(previous)
        try:
            built.rename(target)
        except OSError:
            if previous.exists():
                previous.rename(target)
            raise
        remove_tree(previous)
    make_read_only(target)
    return target


def install_systems(app_root: Path, ids: list[str], cat: Path | None = None, base_system: str | None = None) -> list[str]:
    """Install `ids`; if `base_system` is given, configure `flujo.uxyn.json` to `trabajar_con` it."""
    place_fn = _colocar if _colocar is not _ORIG_PLACE else _place_system
    with transaction.transaccion(app_root, "instalar", sistemas=list(ids)):
        app_root = Path(app_root).resolve()
        if base_system and base_system not in ids and not installed_dir(app_root, base_system).exists():
            raise ValueError(f"--base {base_system}: instálalo en la misma orden o antes")
        done = []
        for system_id in ids:
            if installed_dir(app_root, system_id).exists():
                raise FileExistsError(f"«{system_id}» ya está instalado; usa actualizar")
            place_fn(app_root, system_id, cat)
            base.carpeta_trabajo(installed_dir(app_root, system_id))
            done.append(system_id)
        import core
        for system_id in done:
            core.escribir_recibo(app_root, installed_dir(app_root, system_id), origen="instalar")
        generate.regenerate(app_root)
        if base_system:
            errors = generate.save_flow(app_root, {**generate.read_flow(app_root), "modo": "trabajar_con", "trabajar_con": base_system})
            if errors:
                raise ValueError("flujo.uxyn.json no cambió: " + "; ".join(errors))
        return done


def system_status(app_root: Path, cat: Path | None = None, versions: dict[str, str] | None = None) -> list[dict]:
    """Return status per installed system: installed/catalog version, integrity, receipt, and upgradability."""
    import core
    available = versions if versions is not None else sources.versiones(cat)
    app_root = Path(app_root)
    core.asegurar_recibos(app_root, origen="estado")
    core_report = core.comprobar(app_root, alertar=False)
    by_id = {item["id"]: item for item in core_report["sistemas"]}
    result = []
    for manifest in generate.installed_systems(app_root):
        core_info = by_id.get(manifest["id"]) or {}
        report = core_info.get("integridad") or base.comprobar_integridad(installed_dir(app_root, manifest["id"]))
        in_catalog = available.get(manifest["id"])
        upgradable = bool(in_catalog) and manifest.get("version") != "?" and spec.version_tuple(str(in_catalog)) > spec.version_tuple(manifest["version"])
        result.append({
            "id": manifest["id"], "titulo": manifest.get("titulo", ""), "descripcion": manifest.get("descripcion", ""),
            "version": manifest.get("version"), "catalogo": in_catalog,
            "integro": bool(core_info.get("integro", base.integro(report))), "informe": report,
            "sin_recibo": bool(core_info.get("sin_recibo")), "recibo_roto": bool(core_info.get("recibo_roto")),
            "actualizable": upgradable,
        })
    return result


def update_systems(app_root: Path, ids: list[str] | None = None, cat: Path | None = None, force: bool = False) -> list[str]:
    """Update or repair altered systems; updates all installed systems when `ids` is None."""
    place_fn = _colocar if _colocar is not _ORIG_PLACE else _place_system
    with transaction.transaccion(app_root, "actualizar", sistemas=list(ids) if ids else None):
        app_root = Path(app_root).resolve()
        done = []
        previous = generate.installed_systems(app_root)
        for item in system_status(app_root, cat):
            if ids and item["id"] not in ids:
                continue
            if not item["catalogo"]:
                continue
            downgrade = spec.version_tuple(item["catalogo"]) < spec.version_tuple(item["version"]) if item["version"] != "?" else False
            if downgrade and not force:
                raise ValueError(f"«{item['id']}»: el catálogo ({item['catalogo']}) es más antiguo que lo instalado ({item['version']}); usa --forzar")
            if item["actualizable"] or not item["integro"] or force:
                place_fn(app_root, item["id"], cat)
                done.append(item["id"])
        for system_id in ids or []:
            if not installed_dir(app_root, system_id).exists():
                raise FileNotFoundError(f"«{system_id}» no está instalado")
        import core
        for system_id in done:
            core.escribir_recibo(app_root, installed_dir(app_root, system_id), origen="actualizar")
        generate.regenerar(app_root, previous)
        return done


def remove_system(app_root: Path, system_id: str, with_work: bool = False) -> None:
    with transaction.transaccion(app_root, "quitar", sistemas=[system_id]):
        app_root = Path(app_root).resolve()
        folder = installed_dir(app_root, system_id)
        if not base.tiene_manifiesto(folder):
            raise FileNotFoundError(f"«{system_id}» no está instalado")
        previous = [base.leer_manifiesto(folder)]
        remove_tree(folder)
        f_path = generate.flow_path(app_root)
        if f_path.is_file():
            flow = generate.read_flow(app_root)
            flow["leer_por_defecto"] = [item for item in flow.get("leer_por_defecto", []) if item != system_id]
            flow["secuencia"] = [item for item in flow.get("secuencia", []) if item != system_id]
            if flow.get("trabajar_con") == system_id:
                flow["trabajar_con"] = None
            if spec.validate_flow(flow):
                flow["modo"] = "manual"
            generate.save_flow(app_root, flow)
        generate.regenerar(app_root, previous)
    if with_work:
        remove_tree(app_root / base.CARPETA_TRABAJO / system_id)


def detach_project(app_root: Path, with_work: bool = False) -> list[str]:
    """Detach uxyngraphar from the project while preserving `.uxyngraphar/trabajo/` unless `with_work`."""
    with transaction.transaccion(app_root, "retirar"):
        app_root = Path(app_root).resolve()
        previous = generate.installed_systems(app_root)
        ids = [manifest["id"] for manifest in previous]
        remove_tree(app_root / base.CARPETA_SISTEMAS_DE_GOBERNANZA)
        for path in (app_root / base.CARPETA_RAIZ / spec.INDEX_FILE, generate.flow_path(app_root)):
            path.unlink(missing_ok=True)
        for filename in (*generate.AGENT_FILES, *generate.OPTIONAL_AGENT_FILES):
            target = app_root / filename
            if target.is_file() and not target.is_symlink():
                cleaned = generate.remove_block(target.read_text(encoding="utf-8"))
                if cleaned.strip():
                    target.write_text(cleaned, encoding="utf-8")
                else:
                    target.unlink()
        # Full detach: strip engine Claude/ignore rules without re-applying FIXED_PATHS
        # (deny_rules([]) still lists proceso/ core paths for live installs).
        protections._sync_deny_rules(app_root, [], previous)
        protections._sync_exclusions(app_root, [])
        claude_path = app_root / protections.CLAUDE_SETTINGS
        if claude_path.is_file() and protections.read_claude_settings(claude_path) in ({}, {"permissions": {}}, {"permissions": {"deny": []}}):
            claude_path.unlink()
    app_root = Path(app_root).resolve()
    import integration
    integration.remove_all(app_root)
    if with_work:
        remove_tree(app_root / base.CARPETA_TRABAJO)
    for folder in (app_root / protections.CLAUDE_SETTINGS).parent, app_root / base.CARPETA_RAIZ:
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
    return ids


def repair_project(app_root: Path, cat: Path | None = None) -> list[str]:
    """Restore interrupted transactions, clean leftovers, rebuild altered systems, and regenerate metadata."""
    app_root = Path(app_root).resolve()
    with transaction.candado(app_root, "reparar"):
        return _repair_repo(app_root, cat)


def _repair_repo(app_root: Path, cat: Path | None) -> list[str]:
    place_fn = _colocar if _colocar is not _ORIG_PLACE else _place_system
    done = []
    interrupted = transaction.interrumpida(app_root)
    if interrupted:
        transaction.restaurar(app_root, interrupted)
        done.append(f"cambio interrumpido deshecho (respaldo {interrupted.name})")
    systems_dir = app_root / base.CARPETA_SISTEMAS_DE_GOBERNANZA
    for leftover in sorted(systems_dir.glob(".*")) if systems_dir.is_dir() else []:
        if leftover.name.endswith(".anterior") and not (systems_dir / leftover.name[1:-len(".anterior")]).exists():
            leftover.rename(systems_dir / leftover.name[1:-len(".anterior")])
            done.append(f"{leftover.name[1:-len('.anterior')]}: recuperado de un cambio cortado")
        elif leftover.is_dir():
            remove_tree(leftover)
            done.append(f"{leftover.name}: resto de un cambio cortado retirado")
    if not systems_dir.is_dir():
        return done
    previous_backup = transaction.ultimo(app_root)
    with transaction.transaccion(app_root, "reparar"):
        available = sources.versiones(cat)
        for item in system_status(app_root, cat, available):
            if item["integro"]:
                continue
            if item["catalogo"] == item["version"]:
                place_fn(app_root, item["id"], cat)
                import core as _core
                _core.escribir_recibo(app_root, installed_dir(app_root, item["id"]), origen="reparar")
                done.append(f"{item['id']}: reconstruido (estaba alterado)")
            else:
                done.append(f"{item['id']}: alterado; el catálogo trae la {item['catalogo'] or '—'} y no la {item['version']}: actualízalo para rehacerlo")
        f_path = generate.flow_path(app_root)
        bad_flow = False
        if f_path.is_file():
            try:
                bad_flow = bool(spec.validate_flow(generate.read_flow(app_root), {m["id"] for m in generate.installed_systems(app_root)}))
            except ValueError:
                bad_flow = True
        if bad_flow:
            candidates = [transaction.carpeta_respaldos(app_root) / transaction.FLUJO_BUENO]
            if previous_backup:
                candidates.append(previous_backup / "copia" / base.CARPETA_RAIZ / spec.FLOW_FILE)
            installed_ids = {m["id"] for m in generate.installed_systems(app_root)}
            for candidate in candidates:
                try:
                    text = candidate.read_text(encoding="utf-8") if candidate.is_file() else ""
                    parsed = json.loads(text) if text else None
                except (OSError, ValueError):
                    parsed = None
                if parsed is not None and not spec.validate_flow(parsed, installed_ids):
                    f_path.write_text(text, encoding="utf-8")
                    done.append("flujo.uxyn.json: inválido; restaurado del último respaldo")
                    break
            else:
                f_path.unlink()
                done.append("flujo.uxyn.json: inválido; vuelve a modo manual")
        generate.regenerate(app_root)
    import core
    for system_id in core.asegurar_recibos(app_root, origen="reparar"):
        done.append(f"{system_id}: recibo externo asegurado")
    return done


def _decode_output(output) -> str:
    return output.decode("utf-8", "replace") if isinstance(output, bytes) else (output or "")


def run_check(app_root: Path, system_id: str, check_path: str, timeout: float = VERIFY_TIMEOUT_SECONDS) -> dict:
    """Run a single verification script in its own process with a timeout (exit 124 on timeout)."""
    folder = installed_dir(Path(app_root), system_id)
    try:
        proc = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(folder / check_path)],
            cwd=app_root, capture_output=True, text=True, encoding="utf-8", errors="replace",
            stdin=subprocess.DEVNULL, timeout=timeout,
        )
        code, output = proc.returncode, (proc.stdout + proc.stderr).strip()
    except subprocess.TimeoutExpired as exc:
        code = TIMEOUT_EXIT_CODE
        output = (_decode_output(exc.stdout) + _decode_output(exc.stderr)).strip() + f"\nexcedió {timeout:g} s"
    return {"sistema": system_id, "verificacion": check_path, "codigo": code, "salida": output.strip()}


def verify_project(app_root: Path, timeout: float = VERIFY_TIMEOUT_SECONDS, jobs: int = 1) -> list[dict]:
    """Run every installed system's verification scripts, preserving deterministic output order."""
    tasks = [(m["id"], check) for m in generate.installed_systems(app_root) for check in m.get("verificaciones", [])]
    if jobs <= 1:
        return [run_check(app_root, sid, chk, timeout) for sid, chk in tasks]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        return list(pool.map(lambda task: run_check(app_root, task[0], task[1], timeout), tasks))


def verify_exit_code(results: list[dict]) -> int:
    """Return 0 if all passed, 1 if any check reported issues, 2 if any crashed or timed out."""
    def failed_to_run(row: dict) -> bool:
        return row["codigo"] == TIMEOUT_EXIT_CODE or row["codigo"] < 0 or "Traceback (most recent call last)" in row["salida"]
    if any(failed_to_run(row) for row in results):
        return 2
    return 1 if any(row["codigo"] for row in results) else 0


# 1.x compatibility aliases
fuentes, esp, generar, protecciones, transaccion = sources, spec, generate, protections, transaction
SEGUNDOS_VERIFICAR, AGOTADO = VERIFY_TIMEOUT_SECONDS, TIMEOUT_EXIT_CODE
borrar_arbol, solo_lectura, carpeta_instalada = remove_tree, make_read_only, installed_dir
_colocar, _ORIG_PLACE = _place_system, _place_system
reparar, codigo_verificacion = repair_project, verify_exit_code


def instalar(raiz_app: Path, ids: list[str], cat: Path | None = None, sistema_base: str | None = None) -> list[str]:
    return install_systems(raiz_app, ids, cat=cat, base_system=sistema_base)
def estado(raiz_app: Path, cat: Path | None = None, versiones: dict[str, str] | None = None) -> list[dict]:
    return system_status(raiz_app, cat=cat, versions=versiones)
def actualizar(raiz_app: Path, ids: list[str] | None = None, cat: Path | None = None, forzar: bool = False) -> list[str]:
    return update_systems(raiz_app, ids=ids, cat=cat, force=forzar)
def quitar(raiz_app: Path, pid: str, con_trabajo: bool = False) -> None:
    remove_system(raiz_app, pid, with_work=con_trabajo)
def desinstalar(raiz_app: Path, con_trabajo: bool = False) -> list[str]:
    return detach_project(raiz_app, with_work=con_trabajo)
def ejecutar_verificacion(raiz_app: Path, pid: str, v: str, segundos: float = VERIFY_TIMEOUT_SECONDS) -> dict:
    return run_check(raiz_app, pid, v, timeout=segundos)
def verificar(raiz_app: Path, segundos: float = VERIFY_TIMEOUT_SECONDS, trabajos: int = 1) -> list[dict]:
    return verify_project(raiz_app, timeout=segundos, jobs=trabajos)
