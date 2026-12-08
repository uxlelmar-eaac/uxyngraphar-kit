#!/usr/bin/env python3
"""uxyngraphar: catálogo e instalación de sistemas de gobernanza para tus repos.

  uxyngraphar                       abre el panel (si hay una persona delante; si no, esta ayuda)
  uxyngraphar <comando> …           comandos de sistemas: catalogo, crear, instalar, actualizar, quitar, estado,
                                    verificar, indice, flujo, panel…  (uxyngraphar --help)

La herramienta en este equipo (cada uno con --help):
  uxyngraphar version               versión activa y versiones guardadas
  uxyngraphar autoactualizar [--version X.Y.Z] [--reparar]   descarga, comprueba e instala la última (o esa) versión
  uxyngraphar usar X.Y.Z            vuelve a una versión guardada (la descarga si falta); «usar anterior» vuelve a la previa
  uxyngraphar reparar [--proyectos] [--sin-descargar]   arregla la herramienta (y los proyectos registrados)
  uxyngraphar desinstalar [--alcance todo|herramienta|proyectos|accesos] [--proyectos RUTA,RUTA] [--con-trabajo]
                          [--con-catalogo] [--simular] [--si]       sin --alcance pregunta qué quitar

Los sistemas que escribes (crear, generar, Taller) viven en el catálogo local, fuera de las versiones:
~/.uxyngraphar-local/catalogo/ (o UXYNGRAPHAR_CATALOGO). Reparar, actualizar o cambiar de versión no los tocan.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import path_motor  # noqa: E402,F401

import arranque as ar  # noqa: E402
import kit_home as home_mod  # noqa: E402
import cli  # noqa: E402
import tool as tool_mod  # noqa: E402

TOOL_COMMANDS = (
    "version", "self-update", "use", "repair", "uninstall", "_self-check", "_home",
    # Spanish 1.x aliases (normalize_argv maps these to EN before main sees them, but keep for safety)
    "autoactualizar", "usar", "reparar", "desinstalar", "_autocomprobar", "_casa",
)
MODULES = (
    "scaffolding", "artifact", "audit", "kit_home", "catalog", "cli", "completion", "uninstall", "diagnostics",
    "entry", "specification", "saved_flows", "sources", "generator", "generate", "groups", "tool",
    "integration", "naming", "panel", "pieces", "processes", "protections", "vocabulary", "projects", "remote",
    "repair", "repo", "panel_routes", "transaction", "repo_memories", "git_ignore", "github_backup", "shortcuts",
    "bootstrap", "i18n", "env_aliases", "api_aliases", "cli_aliases", "mcp_aliases",
    # Spanish 1.x facade aliases still importable
    "andamiaje", "artefacto", "auditoria", "casa", "catalogo", "completado", "desinstalacion", "diagnostico",
    "entrada", "especificacion", "flujos_guardados", "fuentes", "generador", "generar", "grupos", "herramienta",
    "integracion", "nomenclatura", "piezas", "procesos", "protecciones", "vocabulario", "proyectos", "remoto",
    "reparacion", "rutas_panel", "transaccion", "memorias_repo", "git_ignorar", "respaldo_github", "accesos",
    "arranque",
)
UNINSTALL_SCOPES = ("all", "tool", "projects", "shortcuts", "todo", "herramienta", "proyectos", "accesos")
_DESC_KEYS = {
    "version": "cli.tool.version.desc",
    "self-update": "cli.tool.self_update.desc", "autoactualizar": "cli.tool.self_update.desc",
    "use": "cli.tool.use.desc", "usar": "cli.tool.use.desc",
    "repair": "cli.tool.repair.desc", "reparar": "cli.tool.repair.desc",
    "uninstall": "cli.tool.uninstall.desc", "desinstalar": "cli.tool.uninstall.desc",
    "_self-check": "cli.tool.self_check.desc", "_autocomprobar": "cli.tool.self_check.desc",
    "_home": "cli.tool.home.desc", "_casa": "cli.tool.home.desc",
}


def version() -> str:
    return (ROOT / "VERSION").read_text(encoding="utf-8").strip()


def home() -> Path:
    return Path(ar.carpeta_home())


def build_tool_parser(cmd: str) -> argparse.ArgumentParser:
    """Localized ArgumentParser for tool-level commands."""
    import i18n
    i18n.apply_argparse()
    parser = argparse.ArgumentParser(prog=f"uxyngraphar {cmd}", description=i18n.t(_DESC_KEYS[cmd], domain="cli") if cmd in _DESC_KEYS else "")
    if cmd in ("self-update", "autoactualizar"):
        parser.add_argument("--version", default="", metavar="X.Y.Z")
        parser.add_argument("--repair", "--reparar", dest="repair", action="store_true")
    elif cmd in ("use", "usar"):
        parser.add_argument("version", metavar="X.Y.Z|previous")
    elif cmd in ("repair", "reparar"):
        parser.add_argument("--projects", "--proyectos", dest="projects", action="store_true")
        parser.add_argument("--no-download", "--sin-descargar", dest="no_download", action="store_true")
    elif cmd in ("uninstall", "desinstalar"):
        parser.add_argument("--scope", "--alcance", dest="scope", choices=UNINSTALL_SCOPES)
        parser.add_argument("--projects", "--proyectos", dest="projects", default="")
        parser.add_argument("--with-work", "--con-trabajo", dest="with_work", action="store_true")
        parser.add_argument("--with-catalog", "--con-catalogo", dest="with_catalog", action="store_true")
        parser.add_argument("--dry-run", "--simular", dest="dry_run", action="store_true")
        parser.add_argument("--yes", "--si", dest="yes", action="store_true")
    elif cmd in ("_home", "_casa"):
        parser.add_argument("action", choices=("migrate", "migrar"))
    return parser


def cmd_version(_args: argparse.Namespace) -> int:
    print(f"uxyngraphar {version()}")
    saved = ar.versiones_guardadas(str(home()))
    if saved:
        active = ar.version_activa(str(home()))
        record = ar.leer_registro(str(home()))
        print(f"Carpeta: {home()}\nVersiones guardadas: " + ", ".join(f"{v} (activa)" if v == active else v for v in saved))
        if record.get("anterior"):
            print(f"Anterior: {record['anterior']}  (volver:  uxyngraphar usar anterior)")
    return 0


def _self_update(ver: str, repair: bool = False) -> int:
    ver = ver.lstrip("v")
    if ver and not ar.VERSION_RE.match(ver):
        print(f"error: versi\u00f3n no v\u00e1lida \u00ab{ver}\u00bb: usa el formato X.Y.Z (por ejemplo --version 1.5.16)", file=sys.stderr)
        return 2
    home().mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=home()) as tmp_dir:
        try:
            installer = tool_mod.descargar_instalador(ver, tmp_dir)
        except ar.ErrorInstalacion as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        target = ver or tool_mod.version_del_instalador(installer)
        extra = ["--version", ver] if ver else []
        folder = home() / "versiones" / target if target else None
        if repair or (folder and ar.version_completa(str(folder)) and not ar.coincide_con_publicada(str(folder), target)):
            extra.append("--reparar")
        return subprocess.call([sys.executable, installer, *tool_mod.argumentos_instalador(), *extra])


def cmd_self_update(args: argparse.Namespace) -> int:
    return _self_update(args.version, getattr(args, "repair", getattr(args, "reparar", False)))


def cmd_use(args: argparse.Namespace) -> int:
    requested = args.version.lstrip("v")
    if requested in ("anterior", "previous"):
        requested = ar.leer_registro(str(home())).get("anterior", "")
        if not requested:
            print("No hay una versi\u00f3n anterior registrada.  (versiones guardadas:  uxyngraphar version)", file=sys.stderr)
            return 1
    if not ar.VERSION_RE.match(requested):
        print("Uso:  uxyngraphar usar X.Y.Z | anterior   (versiones guardadas:  uxyngraphar version)", file=sys.stderr)
        return 2
    try:
        res = tool_mod.usar(requested)
    except (ValueError, ar.ErrorInstalacion) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if res.get("estado") == "en_curso":
        return _self_update(requested)
    print("\n".join(res["lineas"]))
    return 0


def cmd_repair(args: argparse.Namespace) -> int:
    import repair as reparacion

    try:
        report = reparacion.reparar(getattr(args, "projects", getattr(args, "proyectos", False)), descargar=not getattr(args, "no_download", getattr(args, "sin_descargar", False)))
    except ar.ErrorInstalacion as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for item in report["hechos"]:
        print(f"  arreglado: {item}")
    for issue in report["problemas"]:
        print(f"  PROBLEMA: {issue}")
    rows = report.get("proyectos", [])
    for row in rows:
        status = f"ERROR: {row['error']}" if row["error"] else ("; ".join(row["hechos"]) or "sano")
        print(f"  {row['nombre']}: {status}")
    if report.get("nota"):
        print(f"  nota: {report['nota']}")
    errors = [row for row in rows if row["error"]]
    if not report["hechos"] and not report["problemas"] and not errors and not any(r["hechos"] for r in rows):
        print("Todo estaba bien: no hubo nada que reparar.")
    elif not report["problemas"] and not errors:
        print("Reparaci\u00f3n terminada: todo queda bien.")
    if report["problemas"]:
        print("\nSi la herramienta no arranca, el instalador de una l\u00ednea con --reparar la rehace sin tocar tus proyectos.")
    return 1 if report["problemas"] or errors else 0


def _would_delete_msg(count: int, verb: str) -> str:
    return f"{verb} 1 sistema que escribiste" if count == 1 else f"{verb}n {count} sistemas que escribiste"


def _confirm(prompt: str, valid: tuple[str, ...] = ("s", "si", "s\u00ed", "y", "yes")) -> bool:
    try:
        return input(prompt).strip().lower() in valid
    except (EOFError, KeyboardInterrupt):
        return False


def cmd_uninstall(args: argparse.Namespace) -> int:
    import uninstall as uninstall_mod

    scope = getattr(args, "scope", None) or getattr(args, "alcance", None) or ""
    paths = [p for p in str(getattr(args, "projects", getattr(args, "proyectos", "")) or "").split(",") if p]
    with_work = getattr(args, "with_work", getattr(args, "con_trabajo", False))
    if not scope:
        if getattr(args, "yes", getattr(args, "si", False)):
            scope = "herramienta"
        elif uninstall_mod.esp.base.terminal_interactiva():
            chosen = uninstall_mod.preguntar()
            if not chosen:
                print("Sin cambios.")
                return 0
            scope, paths, with_work = chosen
        else:
            print("Indica qu\u00e9 quitar con --alcance " + "|".join(uninstall_mod.ALCANCES) + " (y --si para no preguntar).", file=sys.stderr)
            return 2
    try:
        plan = uninstall_mod.ejecutar(scope, paths or None, with_work, simular=True)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(uninstall_mod.texto_informe(plan))
    if getattr(args, "dry_run", getattr(args, "simular", False)):
        return 0
    interactive = uninstall_mod.esp.base.terminal_interactiva()
    if not getattr(args, "yes", getattr(args, "si", False)):
        if not interactive:
            print("Sin cambios: sin terminal no puedo preguntar; repite con --si para desinstalar.", file=sys.stderr)
            return 2
        if not _confirm("\u00bfSeguir con la desinstalaci\u00f3n? [s/N] "):
            print("Sin cambios.")
            return 0
    with_catalog = getattr(args, "with_catalog", getattr(args, "con_catalogo", False))
    if plan.get("catalogo") and not with_catalog:
        if getattr(args, "yes", getattr(args, "si", False)) or not interactive:
            msg = _would_delete_msg(len(plan["catalogo"]), "se borrar\u00eda")
            print(f"Sin cambios: {msg}. Mu\u00e9velos antes fuera de {home()} o a\u00f1ade --con-catalogo para borrarlos tambi\u00e9n.", file=sys.stderr)
            return 2
        prompt_msg = _would_delete_msg(len(plan["catalogo"]), "Se borrar\u00e1")
        with_catalog = _confirm(f"{prompt_msg} (lista de arriba). Escribe \u00abborrar\u00bb para confirmarlo: ", ("borrar",))
        if not with_catalog:
            print("Sin cambios: tus sistemas siguen donde estaban.")
            return 0
    report = uninstall_mod.ejecutar(scope, paths or None, with_work, con_catalogo=with_catalog)
    print(uninstall_mod.texto_informe(report))
    if report.get("informe"):
        print(f"Informe guardado en {report['informe']}")
    return 1 if report["pendiente"] else 0


def cmd_self_check(_args: argparse.Namespace) -> int:
    """Smoke check run by the installer before activating a version."""
    import importlib
    for mod in MODULES:
        try:
            importlib.import_module(mod)
        except ImportError:
            continue
    import catalog
    import specification as spec
    bad = {m["id"]: m["errores"] for m in catalog.listar(spec.CATALOGO) if m["errores"]}
    if bad:
        print(f"catalog errors: {bad}")
        return 1
    print(f"ok {version()}")
    return 0


def cmd_home_migrate(_args: argparse.Namespace) -> int:
    code, message = home_mod.migrar()
    print(message)
    return code


_TOOL_DISPATCH = {
    "version": "cmd_version",
    "self-update": "cmd_self_update",
    "autoactualizar": "cmd_self_update",
    "use": "cmd_use",
    "usar": "cmd_use",
    "repair": "cmd_repair",
    "reparar": "cmd_repair",
    "uninstall": "cmd_uninstall",
    "desinstalar": "cmd_uninstall",
    "_self-check": "cmd_self_check",
    "_autocomprobar": "cmd_self_check",
    "_home": "cmd_home_migrate",
    "_casa": "cmd_home_migrate",
}


def _execute(cmd: str, args: argparse.Namespace) -> int:
    try:
        fn_name = _TOOL_DISPATCH.get(cmd, "cmd_" + cmd.replace("-", "_"))
        return globals()[fn_name](args)
    except OSError as exc:
        print(f"error: {home_mod.mensaje_de_error(exc)}", file=sys.stderr)
        return 1


def main(argv: list[str] | None = None) -> int:
    ar.preparar_consola()
    import cli_aliases, i18n  # noqa: E401
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    lang_flag, cleaned = cli_aliases.extract_lang_flag(raw_argv)
    if lang_flag:
        i18n.set_lang(lang_flag)
    argv = cli_aliases.normalize_argv(cleaned)
    if not argv:
        if ar.puede_abrir_panel():
            return cli.main(["panel"])
        print(__doc__)
        return 0
    if argv[0] in ("--version", "-V"):
        argv[0] = "version"
    if argv[0] in ("ayuda", "-h", "--help"):
        print(__doc__)
        return cli.main(["--help"]) if argv[0] != "ayuda" else 0
    is_catalog_version = argv[0] == "version" and len(argv) > 1 and argv[1] not in ("-h", "--help")
    if argv[0] in TOOL_COMMANDS and not is_catalog_version:
        args = build_tool_parser(argv[0]).parse_args(argv[1:])
        if argv[0] in ("version", "_self-check", "_home", "_autocomprobar", "_casa") or getattr(args, "dry_run", False) or getattr(args, "simular", False):
            return _execute(argv[0], args)
        import audit as auditoria
        try:
            code = _execute(argv[0], args)
        except BaseException as exc:
            auditoria.registrar(argv[0], error=f"{type(exc).__name__}: {exc}", argumentos=argv[1:])
            raise
        auditoria.registrar(argv[0], error="" if code == 0 else f"c\u00f3digo {code}", argumentos=argv[1:])
        return code
    return cli.main(argv)


class _LineBufferedStdout:
    """Line-buffered stdout that suppresses BrokenPipeError on early consumer exit."""

    def __init__(self, stream):
        self._stream, self._broken = stream, False
        try:
            stream.reconfigure(line_buffering=True)
        except (AttributeError, ValueError):
            pass

    @property
    def _rota(self) -> bool:
        return self._broken

    def _break_pipe(self) -> None:
        self._broken = True
        try:
            import os
            os.dup2(os.open(os.devnull, os.O_WRONLY), self._stream.fileno())
        except (OSError, ValueError, AttributeError):
            pass

    def write(self, text: str) -> int:
        if not self._broken:
            try:
                return self._stream.write(text)
            except BrokenPipeError:
                self._break_pipe()
        return len(text)

    def flush(self) -> None:
        if not self._broken:
            try:
                self._stream.flush()
            except BrokenPipeError:
                self._break_pipe()

    def __getattr__(self, name: str):
        return getattr(self._stream, name)


# 1.x compatibility aliases
RAIZ, HERRAMIENTA, MODULOS, ALCANCES = ROOT, TOOL_COMMANDS, MODULES, ("todo", "herramienta", "proyectos", "accesos")
analizador, _autoactualizar, cmd_autoactualizar, cmd_usar = build_tool_parser, _self_update, cmd_self_update, cmd_use
cmd_reparar, _se_borrarian, _confirmar, cmd_desinstalar = cmd_repair, _would_delete_msg, _confirm, cmd_uninstall
cmd__autocomprobar, cmd__casa, _ejecutar, _SalidaPorLineas = cmd_self_check, cmd_home_migrate, _execute, _LineBufferedStdout

if __name__ == "__main__":
    if sys.stdout is not None:
        sys.stdout = _LineBufferedStdout(sys.stdout)  # type: ignore[assignment]
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130) from None
