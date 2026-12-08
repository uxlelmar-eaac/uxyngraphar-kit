"""Scoped uninstall of uxyngraphar (tool, projects, shortcuts, or everything) for CLI and panel."""
from __future__ import annotations

import os
import subprocess
import tempfile
import time
from pathlib import Path

import kit_home as home_mod
import specification as spec
import generate as gen_mod
import projects as projects_mod
import repo as repo_mod
from .kit_home import ar
import connections
conexiones = connections

SCOPES = ("todo", "herramienta", "proyectos", "accesos")
SCOPE_ALIASES = {"all": "todo", "tool": "herramienta", "projects": "proyectos", "shortcuts": "accesos"}
DESCRIPTIONS = {
    "todo": "la herramienta y uxyngraphar de todos los proyectos registrados",
    "herramienta": "solo la herramienta (n\u00facleo, panel, comando, PATH y accesos directos); tus proyectos no se tocan",
    "proyectos": "uxyngraphar de tus proyectos (todos o los que elijas); la herramienta se queda",
    "accesos": "solo los accesos directos del panel (men\u00fa, escritorio, barra)",
}
base = spec.base


def _project_kind(path: Path) -> str:
    if not path.is_dir():
        return "no_existe"
    return "actual" if (path / base.CARPETA_RAIZ).is_dir() else "sin_uxyngraphar"


def _project_plan(path: str, with_work: bool) -> dict:
    root = Path(path)
    row = {"ruta": path, "nombre": root.name, "tipo": _project_kind(root), "quitar": [], "conservar": []}
    if row["tipo"] == "actual":
        ids = [m["id"] for m in gen_mod.instalados(root)]
        row["quitar"] = [f"{base.CARPETA_SISTEMAS_DE_GOBERNANZA}/{i}/" for i in ids] + [
            f"{base.CARPETA_RAIZ}/{spec.INDICE}", f"{base.CARPETA_RAIZ}/{spec.FLUJO}",
            "bloque uxyngraphar de AGENTES.md/AGENTS.md/CLAUDE.md",
            "protecciones de uxyngraphar (.claude/settings.json, .cursorignore\u2026)",
            "conexiones de tus agentes (entradas MCP de .mcp.json, .cursor/mcp.json, .gemini/settings.json\u2026 y GEMINI.md)",
        ]
        (row["quitar"] if with_work else row["conservar"]).append(f"{base.CARPETA_TRABAJO}/")
    return row


def _belongs_to_home(path: str, home: str) -> bool:
    if not ar.es_nuestro(path):
        return False
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            text = handle.read(4000)
    except OSError:
        return False
    return home in text or repr(home)[1:-1] in text


def launcher_candidates(home: str) -> list[str]:
    registry = ar.leer_registro(home)
    paths = list(registry.get("lanzadores", []))
    dirs = {ar.carpeta_bin(home), os.path.join(home, "bin")}
    if not ar.home_propio():
        dirs.add(os.path.expanduser(os.path.join("~", ".local", "bin")))
    for folder in dirs:
        for name in ("uxyngraphar", "uxyngraphar-lanzador.py", "uxyngraphar.cmd"):
            paths.append(os.path.join(folder, name))
    return sorted({p for p in paths if os.path.isfile(p) and _belongs_to_home(p, home)})


def profiles_with_block() -> list[str]:
    if ar.home_propio():
        return []
    user_home = os.path.expanduser("~")
    candidates = [".bashrc", ".bash_profile", ".profile", ".zshrc", os.path.join(".config", "fish", "config.fish")]
    zdot = os.environ.get("ZDOTDIR")
    paths = [os.path.join(user_home, c) for c in candidates] + ([os.path.join(zdot, ".zshrc")] if zdot else [])
    out = []
    for path in sorted(set(paths)):
        try:
            with open(path, encoding="utf-8", errors="replace") as handle:
                if ar.BLOQUE_INI in handle.read():
                    out.append(path)
        except OSError:
            continue
    return out


def author_systems(home: str) -> list[str]:
    """Return user-authored governance systems that would be deleted alongside `home`."""
    real_home = os.path.normcase(os.path.realpath(home))
    paths: list[str] = []
    cat = Path(ar.carpeta_catalogo_autor(home))
    inside = os.path.normcase(os.path.realpath(cat)).startswith(real_home + os.sep)
    for folder in ([cat] if inside else []) + [Path(home) / "respaldos" / "catalogo"]:
        if folder.is_dir():
            paths += [str(c) for c in sorted(folder.iterdir()) if c.is_dir() and base.tiene_manifiesto(c)]
    trash = Path(home) / "papelera"
    for entry in sorted(trash.iterdir()) if trash.is_dir() else []:
        if entry.is_dir():
            paths += [str(c) for c in sorted(entry.iterdir()) if c.is_dir() and base.tiene_manifiesto(c)]
    paths += [r for _, _, r in ar.sistemas_de_autor_en_versiones(home)]
    return paths


class UnconfirmedCatalog(ValueError):
    """Raised when uninstalling the tool would delete user-authored systems without confirmation."""


def plan_uninstall(scope: str, paths: list[str] | None = None, with_work: bool = False) -> dict:
    scope = SCOPE_ALIASES.get(scope, scope)
    if scope not in SCOPES:
        raise ValueError(f"alcance no v\u00e1lido: {scope} (usa {', '.join(SCOPES)})")
    home = str(home_mod.carpeta())
    registry = ar.leer_registro(home)
    plan = {
        "alcance": scope, "descripcion": DESCRIPTIONS[scope], "con_trabajo": with_work, "proyectos": [],
        "herramienta": [], "accesos": [a.get("ruta", "") for a in registry.get("accesos", [])],
    }
    if scope in ("todo", "proyectos"):
        selected = [str(Path(p).expanduser().resolve()) for p in paths] if (scope == "proyectos" and paths) else projects_mod.listar()
        plan["proyectos"] = [_project_plan(p, with_work) for p in selected]
    plan["catalogo"] = author_systems(home) if scope in ("todo", "herramienta") else []
    if scope in ("todo", "herramienta"):
        plan["herramienta"] = [home] + launcher_candidates(home) + [f"bloque PATH en {p}" for p in profiles_with_block()]
        if registry.get("path_windows"):
            plan["herramienta"].append(f"PATH de usuario de Windows: {registry['path_windows']}")
    return plan


def close_panel(except_pid: int | None = None) -> str:
    import panel
    closed = panel.cerrar_abierto(except_pid)
    return f"panel cerrado (puerto {closed['puerto']})" if closed else ""


def _remove_project(row: dict, with_work: bool) -> dict:
    import connections
    root = Path(row["ruta"])
    result = {"ruta": row["ruta"], "nombre": row["nombre"], "tipo": row["tipo"], "hechos": [], "error": "", "restos": []}
    try:
        if row["tipo"] == "actual":
            ids = repo_mod.desinstalar(root, with_work)
            result["hechos"].append(f"sistemas retirados: {', '.join(ids) or '(ninguno)'}")
        elif row["tipo"] == "no_existe":
            result["hechos"].append("la carpeta ya no existe")
        else:
            result["hechos"].append("no ten\u00eda uxyngraphar")
        if row["tipo"] != "no_existe":
            done, problems = conexiones.retirar_proyecto(root)
            result["hechos"] += done
            if problems:
                result["error"] = "; ".join(problems)
            result["restos"] = project_leftovers(root, with_work)
    except Exception as exc:  # noqa: BLE001 - one failing project must not block others
        result["error"] = str(exc)
    return result


def project_leftovers(root: Path, with_work: bool = False) -> list[str]:
    import connections
    root = Path(root)
    if not root.is_dir():
        return []
    out = []
    folder = root / base.CARPETA_RAIZ
    work_name = Path(base.CARPETA_TRABAJO).name
    extra = sorted(p.name for p in folder.iterdir() if with_work or p.name != work_name) if folder.is_dir() else []
    if extra:
        out.append(f"{base.CARPETA_RAIZ}/{', '.join(extra)}")
    for name in (*gen_mod.ARCHIVOS_AGENTE, *gen_mod.OPCIONALES):
        path = root / name
        if path.is_file() and not path.is_symlink() and gen_mod.INICIO in path.read_text(encoding="utf-8", errors="replace"):
            out.append(f"bloque de uxyngraphar en {name}")
    return sorted(set(out + conexiones.restos(root)))


def remove_from_project(path: str, with_work: bool = False) -> dict:
    row = _project_plan(str(Path(path).resolve()), with_work)
    if row["tipo"] == "no_existe":
        raise FileNotFoundError(f"no existe la carpeta {path}")
    result = _remove_project(row, with_work)
    if result["error"]:
        raise ValueError(result["error"])
    return result


def _delete_home(home: str) -> str:
    if not os.path.isdir(home):
        return ""
    if ar.ES_WINDOWS:
        cmd = f'ping -n 3 127.0.0.1 >nul & rmdir /s /q "{home}"'
        subprocess.Popen(["cmd", "/c", cmd], creationflags=0x00000008 | 0x00000200, close_fds=True)
        return f"{home}: se borrará en unos segundos, al cerrarse uxyngraphar"
    repo_mod.borrar_arbol(Path(home))
    if os.path.isdir(home):
        raise OSError(f"no se pudo borrar {home}")
    return f"{home}: borrada"


def execute_uninstall(scope: str, paths: list[str] | None = None, with_work: bool = False, dry_run: bool = False,
                      from_panel_pid: int | None = None, with_catalog: bool = False) -> dict:
    scope = SCOPE_ALIASES.get(scope, scope)
    plan = plan_uninstall(scope, paths, with_work)
    if dry_run:
        return {**plan, "simulado": True}
    if plan["catalogo"] and not with_catalog:
        names = ", ".join(Path(r).name for r in plan["catalogo"][:8]) + (" \u2026" if len(plan["catalogo"]) > 8 else "")
        plural_n = "n" if len(plan["catalogo"]) != 1 else ""
        noun = "sistema" if len(plan["catalogo"]) == 1 else "sistemas"
        raise UnconfirmedCatalog(
            f"se borrar\u00eda{plural_n} {len(plan['catalogo'])} {noun} que escribiste ({names}); no he tocado nada. "
            "Mu\u00e9velos antes fuera de la carpeta de uxyngraphar o confirma que quieres borrarlos (--con-catalogo; en el panel, la casilla)"
        )
    home = str(home_mod.carpeta())
    report = {**plan, "simulado": False, "resultados": [], "hechos": [], "pendiente": []}
    if scope in ("todo", "herramienta"):
        closed = close_panel(from_panel_pid)
        if closed:
            report["hechos"].append(closed)
    for row in plan["proyectos"]:
        report["resultados"].append(_remove_project(row, with_work))
    if scope == "proyectos":
        for path in {r["ruta"] for r in report["resultados"] if not r["error"]}:
            projects_mod.quitar(path)
    registry = ar.leer_registro(home)
    if scope in ("todo", "herramienta", "accesos"):
        report["hechos"] += ar.quitar_accesos(registry)
        report["hechos"].append("accesos directos retirados")
        if scope == "accesos":
            ar.escribir_registro(home, registry)
    if scope in ("todo", "herramienta"):
        for launcher in launcher_candidates(home):
            os.remove(launcher)
            report["hechos"].append(f"comando retirado: {launcher}")
        for profile in set(profiles_with_block() + [registry.get("perfil", "")]) - {""}:
            if ar.quitar_de_perfil(profile):
                report["hechos"].append(f"PATH: bloque retirado de {profile}")
        if registry.get("path_windows"):
            ar._path_windows(registry["path_windows"], False)
            report["hechos"].append(f"PATH de Windows: {registry['path_windows']} retirado")
        report["hechos"].append(_delete_home(home))
        report["pendiente"] += [f"queda el comando {p}" for p in launcher_candidates(home)]
        report["pendiente"] += [f"queda el bloque PATH en {p}" for p in profiles_with_block()]
        if not ar.ES_WINDOWS and os.path.exists(home):
            report["pendiente"].append(f"queda la carpeta {home}")
    report["pendiente"] += [f"{r['nombre']}: {r['error']}" for r in report["resultados"] if r["error"]]
    report["pendiente"] += [f"{r['nombre']}: queda {x}" for r in report["resultados"] for x in r.get("restos", [])]
    if plan["proyectos"]:
        import connections
        if conexiones.codex_huerfano():
            report["pendiente"].append(f"queda el bloque MCP de uxyngraphar en {conexiones._toml_codex()}")  # noqa: SLF001
    report["informe"] = save_report(report)
    return report


def format_report(report: dict) -> str:
    lines = [
        f"uxyngraphar: desinstalaci\u00f3n \u00ab{report['alcance']}\u00bb \u2014 {report['descripcion']}",
        "(simulaci\u00f3n: no se ha tocado nada)" if report.get("simulado") else time.strftime("%Y-%m-%d %H:%M:%S"),
    ]
    rows = report.get("resultados") or report.get("proyectos") or []
    if rows:
        lines.append("\nProyectos:")
    for row in rows:
        lines.append(f"  {row['nombre']} ({row['tipo']}): {row['ruta']}")
        lines += [f"    - quitar: {q}" for q in row.get("quitar", [])[:15]]
        if len(row.get("quitar", [])) > 15:
            lines.append(f"    - \u2026 y {len(row['quitar']) - 15} m\u00e1s")
        if row.get("conservar"):
            lines.append(f"    \u00b7 se conservan {len(row['conservar'])} archivos propios")
        lines += [f"    {h}" for h in row.get("hechos", [])]
        if row.get("error"):
            lines.append(f"    ERROR: {row['error']}")
    if report.get("catalogo"):
        note = ("se borrar\u00edan con la carpeta de uxyngraphar; mu\u00e9velos antes o confirma que quieres borrarlos"
                if report.get("simulado") else "borrados con la carpeta de uxyngraphar")
        lines.append(f"\nSistemas que escribiste ({len(report['catalogo'])}): {note}")
        lines += [f"  ! {r}" for r in report["catalogo"]]
    if report.get("herramienta"):
        lines.append("\nHerramienta:" if report.get("simulado") else "\nHerramienta quitada:")
        lines += [f"  - {h}" for h in report["herramienta"]]
    if report.get("accesos") and report["alcance"] != "proyectos":
        lines.append("\nAccesos directos:")
        lines += [f"  - {a}" for a in report["accesos"]]
    if report.get("hechos"):
        lines.append("\nHecho:")
        lines += [f"  {h}" for h in report["hechos"] if h]
    if not report.get("simulado"):
        lines.append("\nComprobaci\u00f3n final: " + ("no queda nada." if not report.get("pendiente") else "quedan cosas:"))
        lines += [f"  ! {p}" for p in report.get("pendiente", [])]
    return "\n".join(lines) + "\n"


def save_report(report: dict) -> str:
    path = Path(tempfile.gettempdir()) / f"uxyngraphar-desinstalacion-{time.strftime('%Y%m%d-%H%M%S')}.txt"
    try:
        path.write_text(format_report(report), encoding="utf-8")
    except OSError:
        return ""
    return str(path)


def prompt_uninstall(reader=input, writer=print) -> tuple[str, list[str], bool] | None:
    writer("\u00bfQu\u00e9 quieres desinstalar?")
    for idx, scope in enumerate(SCOPES, 1):
        writer(f"  {idx}. {scope}: {DESCRIPTIONS[scope]}")
    writer("  0. nada (cancelar)")
    choice = reader("Elige un n\u00famero [0]: ").strip()
    if choice not in {str(i) for i in range(1, len(SCOPES) + 1)}:
        return None
    scope = SCOPES[int(choice) - 1]
    paths: list[str] = []
    if scope == "proyectos":
        registered = projects_mod.listar()
        if not registered:
            writer("No hay proyectos registrados.")
            return None
        for idx, path in enumerate(registered, 1):
            writer(f"  {idx}. {path}")
        text = reader("N\u00fameros separados por comas, o \u00abtodos\u00bb [todos]: ").strip().lower()
        if text and text != "todos":
            try:
                paths = [registered[int(n) - 1] for n in text.replace(" ", "").split(",") if n]
            except (ValueError, IndexError):
                writer("Selecci\u00f3n no v\u00e1lida.")
                return None
    with_work = False
    if scope in ("todo", "proyectos"):
        ans = reader("\u00bfBorrar tambi\u00e9n el trabajo de cada proyecto (.uxyngraphar/trabajo/)? [s/N] ")
        with_work = ans.strip().lower() in ("s", "si", "s\u00ed", "y", "yes")
    return scope, paths, with_work


# 1.x compatibility aliases
casa, esp, generar, proyectos, repo = home_mod, spec, gen_mod, projects_mod, repo_mod
ALCANCES, DESCRIPCIONES, CatalogoSinConfirmar = SCOPES, DESCRIPTIONS, UnconfirmedCatalog
_tipo, _plan_proyecto, _de_esta_casa = _project_kind, _project_plan, _belongs_to_home
candidatos_lanzador, perfiles_con_bloque, sistemas_de_autor = launcher_candidates, profiles_with_block, author_systems
_quitar_proyecto, _borrar_casa, texto_informe, guardar_informe = _remove_project, _delete_home, format_report, save_report
planificar = lambda alcance, rutas=None, con_trabajo=False: plan_uninstall(alcance, paths=rutas, with_work=con_trabajo)  # noqa: E731
cerrar_panel = lambda excepto_pid=None: close_panel(except_pid=excepto_pid)  # noqa: E731
restos_proyecto = lambda raiz, con_trabajo=False: project_leftovers(raiz, with_work=con_trabajo)  # noqa: E731
retirar_de_proyecto = lambda ruta, con_trabajo=False: remove_from_project(ruta, with_work=con_trabajo)  # noqa: E731
ejecutar = lambda alcance, rutas=None, con_trabajo=False, simular=False, desde_panel_pid=None, con_catalogo=False: execute_uninstall(  # noqa: E731
    alcance, paths=rutas, with_work=con_trabajo, dry_run=simular, from_panel_pid=desde_panel_pid, with_catalog=con_catalogo)
preguntar = lambda entrada=input, salida=print: prompt_uninstall(reader=entrada, writer=salida)  # noqa: E731
