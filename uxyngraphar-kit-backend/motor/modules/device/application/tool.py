"""Local uxyngraphar tool management: version, updates, version switching, shortcuts, and uninstall."""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import kit_home as home_mod
import projects as projects_mod
import repo as repo_mod
from .kit_home import ar
import uninstall
desinstalacion = uninstall

ENGINE_DIR = Path(__file__).resolve().parents[3]
LATEST_CACHE_TTL = 3600
_latest: dict = {"cuando": 0.0, "version": "", "error": ""}
_job: dict = {"estado": "inactivo", "lineas": [], "version": "", "codigo": None}
_lock = threading.Lock()


def version() -> str:
    return (ENGINE_DIR / "VERSION").read_text(encoding="utf-8").strip()


def is_installed() -> bool:
    """Return True if this engine runs from an installed version (not a repo checkout)."""
    return ENGINE_DIR.parents[1] == (home_mod.carpeta() / "versiones").resolve()


def launcher_path() -> str:
    """Return the installed `uxyngraphar` launcher path, or empty string if not installed."""
    candidates = [
        os.environ.get("UXYNGRAPHAR_LANZADOR", ""),
        home_mod.leer_json("ultima-instalacion.json", {}).get("lanzador", ""),
    ]
    candidates += [x for x in home_mod.leer_json("instalacion.json", {}).get("lanzadores", []) if not x.endswith(".cmd")]
    return next((c for c in candidates if c and os.path.isfile(c)), "")


def info() -> dict:
    home = str(home_mod.carpeta())
    registry = ar.leer_registro(home)
    return {
        "version": version(), "instalada": is_installed(), "carpeta": home, "activa": ar.version_activa(home),
        "guardadas": ar.versiones_guardadas(home), "anterior": registry.get("anterior", ""),
        "ultima_buena": registry.get("ultima_buena", ""), "lanzador": launcher_path(), "python": sys.executable,
    }


def _same_version_other_hash(current: str, published: str) -> bool:
    """Return True if `latest` matches X.Y.Z but the remote zip hash differs from the local copy."""
    if not published or published != current or not is_installed():
        return False
    home = str(home_mod.carpeta())
    folder = os.path.join(home, "versiones", current)
    stamp = ar.leer_marca(folder)
    if not stamp or not stamp.get("sha256"):
        return True
    try:
        remote_hash = ar.huella_zip_publicada(current, intentos=1, espera=8)
    except (ar.ErrorInstalacion, OSError):
        return False
    return bool(remote_hash) and remote_hash != stamp["sha256"]


def latest_version(force: bool = False) -> dict:
    """Query latest published version (cached for 1 hour; fails gracefully offline)."""
    if force or time.time() - _latest["cuando"] > LATEST_CACHE_TTL:
        with tempfile.TemporaryDirectory() as tmp:
            dest = os.path.join(tmp, "SHA256SUMS")
            try:
                ar.descargar(ar.url_ultima("SHA256SUMS"), dest, intentos=1, espera=8)
                _latest.update(version=ar.version_de_sumas(ar.leer_sumas(dest)), error="")
            except (ar.ErrorInstalacion, OSError) as exc:
                _latest.update(version="", error=str(exc))
        _latest["cuando"] = time.time()
    current = version()
    published = _latest["version"]
    is_newer = (
        bool(published)
        and ar.VERSION_RE.match(published) is not None
        and tuple(map(int, published.split("."))) > tuple(map(int, current.split(".")))
    )
    if not is_newer and _same_version_other_hash(current, published):
        is_newer = True
    return {"actual": current, "ultima": published, "hay_nueva": is_newer, "error": _latest["error"]}


def download_installer(requested_version: str, folder: str) -> str:
    """Download the one-line installer for `requested_version` (or latest) into `folder`."""
    ver = requested_version.lstrip("v")
    url = ar.url_de(ver, "instalar-uxyngraphar.py") if ver else ar.url_ultima("instalar-uxyngraphar.py")
    dest = os.path.join(folder, "instalar-uxyngraphar.py")
    ar.descargar(url, dest)
    return dest


def installer_args() -> list[str]:
    return ["--sin-path"] if not ar.leer_registro(str(home_mod.carpeta())).get("perfil") and not ar.ES_WINDOWS else []


def _append_line(line: str) -> None:
    with _lock:
        _job["lineas"].append(line)


def installer_version(path: str) -> str:
    """Read the pinned `VERSION = "X.Y.Z"` embedded by `publish.py` in the one-line installer."""
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                match = re.match(r'^VERSION = "(\d+\.\d+\.\d+)"\s*$', line)
                if match:
                    return match.group(1)
    except OSError:
        return ""
    return ""


def _update_in_background(requested_version: str) -> None:
    """Run installer in background, always ending in `hecho` or `error` so the panel can retry."""
    home = home_mod.carpeta()
    exit_code = 1
    try:
        home.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=home) as tmp:
            _append_line("Descargando el instalador\u2026")
            installer = descargar_instalador(requested_version, tmp)
            target = (requested_version or "").lstrip("v") or installer_version(installer)
            extra: list[str] = ["--version", target] if requested_version else []
            if target and ar.version_completa(os.path.join(str(home), "versiones", target)):
                extra.append("--reparar")
            env = dict(os.environ, UXYNGRAPHAR_CONSOLA="1", UXYNGRAPHAR_SIN_ACCESOS="1", PYTHONIOENCODING="utf-8", NO_COLOR="1")
            proc = subprocess.Popen(
                [sys.executable, installer, "--consola", *installer_args(), *extra],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                env=env, text=True, encoding="utf-8", errors="replace",
            )
            with proc:
                for line in proc.stdout:
                    if line.strip():
                        _append_line(line.rstrip())
                exit_code = proc.wait()
    except ar.ErrorInstalacion as exc:
        _append_line(str(exc))
    except Exception as exc:  # noqa: BLE001 - panel must display the error and allow retries
        _append_line(f"error inesperado: {type(exc).__name__}: {exc}")
    finally:
        try:
            active = ar.version_activa(str(home))
        except Exception:  # noqa: BLE001
            active = ""
        with _lock:
            _job.update(codigo=exit_code, estado="hecho" if exit_code == 0 else "error", version=active)


def update_tool(requested_version: str = "") -> dict:
    """Start background tool update; panel polls `progress()`."""
    with _lock:
        running = _job["estado"] == "en_curso"
        if not running:
            _job.update(estado="en_curso", lineas=[], version="", codigo=None)
    if running:
        return progress()
    threading.Thread(target=_update_in_background, args=(requested_version,), daemon=True).start()
    return progress()


def progress() -> dict:
    with _lock:
        copy = {**_job, "lineas": list(_job["lineas"])}
    return {**copy, "reiniciar": copy["estado"] == "hecho" and copy["version"] != version()}


def use_version(ver: str) -> dict:
    """Activate a saved version (or download it in background if missing or hash-mismatched)."""
    ver = str(ver or "").lstrip("v")
    if not ar.VERSION_RE.match(ver):
        raise ValueError("versi\u00f3n no v\u00e1lida (formato X.Y.Z)")
    home = str(home_mod.carpeta())
    if ver in ar.versiones_guardadas(home):
        folder = os.path.join(home, "versiones", ver)
        if not ar.coincide_con_publicada(folder, ver):
            return update_tool(ver)
        with ar.Candado(home):
            try:
                ar.activar_version(home, ver, launcher_path())
            except ar.ErrorInstalacion as exc:
                raise ValueError(str(exc)) from exc
        return {"estado": "hecho", "version": ver, "lineas": [f"Versi\u00f3n activa: {ver} (comprobada)."], "reiniciar": ver != version()}
    return update_tool(ver)


def rollback_previous() -> dict:
    prev = ar.leer_registro(str(home_mod.carpeta())).get("anterior", "")
    if not prev:
        raise ValueError("no hay una versi\u00f3n anterior registrada")
    return use_version(prev)


def repair_tool(with_projects: bool = False) -> dict:
    import reparacion
    try:
        return reparacion.reparar(with_projects)
    except ar.ErrorInstalacion as exc:
        raise ValueError(str(exc)) from exc


def update_projects() -> list[dict]:
    """Update or repair governance systems across all registered projects."""
    results = []
    for path in projects_mod.listar():
        row = {"ruta": path, "nombre": Path(path).name, "actualizados": [], "error": ""}
        try:
            if not Path(path).is_dir():
                raise FileNotFoundError("la carpeta ya no existe")
            row["actualizados"] = repo_mod.actualizar(Path(path))
        except (ValueError, FileNotFoundError) as exc:
            row["error"] = str(exc)
        except Exception as exc:  # noqa: BLE001 - one failing project must not block others
            row["error"] = f"{type(exc).__name__}: {exc}"
        results.append(row)
    return results


def shortcuts_status() -> dict:
    registry = ar.leer_registro(str(home_mod.carpeta()))
    created = {a.get("tipo") for a in registry.get("accesos", [])}
    return {"disponibles": [{**d, "creado": d["tipo"] in created} for d in ar.accesos_disponibles()], "lanzador": launcher_path()}


def update_shortcuts(kinds: list[str]) -> dict:
    """Reconcile installed desktop/menu shortcuts to match `kinds`."""
    invalid = [k for k in kinds if k not in ar.ACCESO_TIPOS]
    if invalid:
        raise ValueError(f"tipo de acceso no v\u00e1lido: {', '.join(invalid)} (usa {', '.join(ar.ACCESO_TIPOS)}); no he cambiado nada")
    home = str(home_mod.carpeta())
    launcher = launcher_path()
    if not launcher:
        raise ValueError("los accesos directos necesitan la herramienta instalada (comando de instalaci\u00f3n de una l\u00ednea)")
    registry = ar.leer_registro(home)
    warnings = ar.quitar_accesos(registry)
    if kinds:
        warnings += ar.crear_accesos(home, launcher, list(kinds), registry)
    ar.escribir_atomico(os.path.join(home, "instalacion.json"), ar.json.dumps(registry, indent=2, ensure_ascii=True) + "\n")
    return {**shortcuts_status(), "avisos": warnings}


def add_to_path() -> str:
    home = str(home_mod.carpeta())
    registry = ar.leer_registro(home)
    warning = ar.asegurar_path(home, registry)
    ar.escribir_atomico(os.path.join(home, "instalacion.json"), ar.json.dumps(registry, indent=2, ensure_ascii=True) + "\n")
    return warning or "El comando uxyngraphar ya estaba en tu PATH."


def uninstall_tool(scope: str = "herramienta", paths: list[str] | None = None, with_work: bool = False,
                   dry_run: bool = False, with_catalog: bool = False) -> dict:
    """Uninstall by scope (see `uninstall.py`)."""
    import uninstall
    report = desinstalacion.ejecutar(scope, paths or None, with_work, dry_run, desde_panel_pid=os.getpid(), con_catalogo=with_catalog)
    return {**report, "texto": desinstalacion.texto_informe(report)}


# 1.x compatibility aliases
casa, proyectos, repo = home_mod, projects_mod, repo_mod
MOTOR, CACHE_ULTIMA, _ultima, _trabajo, _candado = ENGINE_DIR, LATEST_CACHE_TTL, _latest, _job, _lock
instalada, lanzador, _misma_version_otra_huella = is_installed, launcher_path, _same_version_other_hash
descargar_instalador, argumentos_instalador, _anotar = download_installer, installer_args, _append_line
version_del_instalador, _actualizar_en_fondo = installer_version, _update_in_background
actualizar, progreso, usar, volver_anterior = update_tool, progress, use_version, rollback_previous
actualizar_proyectos, accesos, cambiar_accesos, agregar_path = update_projects, shortcuts_status, update_shortcuts, add_to_path


def ultima(forzar: bool = False) -> dict:
    return latest_version(force=forzar)


def reparar(con_proyectos: bool = False) -> dict:
    return repair_tool(with_projects=con_proyectos)


def desinstalar(alcance: str = "herramienta", rutas: list[str] | None = None, con_trabajo: bool = False,
                simular: bool = False, con_catalogo: bool = False) -> dict:
    return uninstall_tool(scope=alcance, paths=rutas, with_work=con_trabajo, dry_run=simular, with_catalog=con_catalogo)
