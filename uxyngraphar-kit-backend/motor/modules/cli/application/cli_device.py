"""Device-level CLI command handlers for uxyngraphar."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import kit_home as home_mod  # noqa: E402
import catalog  # noqa: E402

from .cli_commands import _json, _lista, _responde_si  # noqa: E402
import connections
conexiones = connections
import tool
herramienta = tool
import mcp_server
mcp_servidor = mcp_server
import projects
proyectos = projects


def cmd_projects(args) -> int:
    import projects

    if args.action in ("add", "remove") and not args.rutas:
        raise ValueError(f"proyectos {args.action}: indica al menos una carpeta")
    if args.action == "add":
        registered = proyectos.listar()
        already = [os.path.isdir(Path(r).expanduser()) and proyectos.registrado(str(Path(r).expanduser()), registered) for r in args.rutas]
        for path, existed in zip(proyectos.agregar(args.rutas), already, strict=True):
            print(f"ya estaba en la lista: {path}" if existed else f"a\u00f1adido: {path}")
    elif args.action == "remove":
        import quitar_proyecto as remove_proj
        for raw in args.rutas:
            path = str(Path(raw).expanduser().resolve())
            existed = proyectos.registrado(path)
            if not existed and not getattr(args, "todo", False):
                raise ValueError(f"no est\u00e1 en la lista de proyectos: {raw}")
            if getattr(args, "todo", False):
                plan = remove_proj.plan(path)
                print(f"Quitar todo lo de uxyngraphar de {plan['ruta']}:")
                for line in [*(f"  borrar  {x}" for x in plan["borrar"]), *(f"  editar  {x}" for x in plan["editar"]),
                             *(f"  respaldar (lo modificaste) {x}" for x in plan["respaldar"]),
                             *(f"  conservar {x}" for x in plan["ajenos"] + plan["conservar"])]:
                    print(line)
                if not plan["existe"]:
                    print("  la carpeta ya no existe: solo se quita de la lista")
                if not getattr(args, "yes", getattr(args, "si", False)):
                    if not sys.stdin.isatty():
                        raise ValueError("quitar todo cambia archivos del proyecto: a\u00f1ade --si para confirmarlo")
                    if not _responde_si("\u00bfLo quito todo? [s/N] ", "quitar todo cambia archivos del proyecto: a\u00f1ade --si para confirmarlo"):
                        print("No he tocado nada.")
                        return 1
            res = remove_proj.quitar(path, bool(getattr(args, "todo", False)))
            for done in res["hechos"]:
                print(f"  {done}")
            if res.get("backup") or res.get("respaldo"):
                print(f"  copia de lo que hab\u00edas modificado: {res['respaldo']}")
            for grp in res["grupos_borrados"]:
                print(f"  grupo \u00ab{grp}\u00bb borrado (se quedaba con un solo proyecto)")
            for grp in res["grupos_actualizados"]:
                print(f"  sale del grupo \u00ab{grp}\u00bb")
            print(f"quitado de la lista: {raw}" if existed else f"limpiado (no estaba en la lista): {raw}")
    elif args.action == "search":
        found = proyectos.buscar(args.rutas[0] if args.rutas else ".")
        for item in found:
            print(f"{item['ruta']}" + (" (ya en la lista)" if item["registrado"] else ""))
        if not found:
            base = Path(args.rutas[0] if args.rutas else ".").resolve()
            print(f"No encontr\u00e9 proyectos (repos git o carpetas con uxyngraphar) en {base}.")
    else:
        listing = proyectos.resumenes()
        for item in listing:
            if not item["existe"]:
                mark = "NO EXISTE"
            else:
                upd = f", {item['actualizables']} por actualizar" if item["actualizables"] else ""
                alt = f", {item['alterados']} alterados" if item["alterados"] else ""
                mark = f"{len(item['sistemas'])} sistemas{upd}{alt}"
            print(f"{item['ruta']}\t{mark}")
        if not listing:
            print("No tienes proyectos en la lista. A\u00f1ade uno con \u00abuxyngraphar proyectos agregar RUTA\u00bb (o desde el panel).")
    return 0


def cmd_saved_flows(args) -> int:
    import saved_flows as saved

    required = {
        "save": "NOMBRE", "apply": "ID", "delete": "ID", "export": "ID", "guardar": "NOMBRE", "aplicar": "ID", "borrar": "ID", "exportar": "ID",
        "import": "ARCHIVO", "publish": "ID", "fetch": "EDITOR/FLUJO",
    }
    if args.action in required and not args.args:
        raise ValueError(f"flujos-guardados {args.action}: falta {required[args.action]}")
    if args.action in ("save", "guardar"):
        print(saved.desde_proyecto(Path(args.repo).resolve(), " ".join(args.args), args.description))
    elif args.action in ("apply", "aplicar"):
        code = 0
        for res in saved.aplicar(args.args[0], args.args[1:] or [args.repo]):
            detail = f"ERROR {res['error']}" if res["error"] else f"aplicado; instalados: {', '.join(res['instalados']) or '(ninguno)'}"
            print(f"{res['ruta']}: {detail}")
            code = code or (1 if res["error"] else 0)
        return code
    elif args.action in ("delete", "borrar"):
        saved.borrar(args.args[0])
        print(f"borrado: {args.args[0]}")
    elif args.action in ("export", "exportar"):
        print(json.dumps(saved.exportar(args.args[0]), ensure_ascii=False, indent=2))
    elif args.action == "import":
        print(saved.importar(json.loads(Path(args.args[0]).read_text(encoding="utf-8"))))
    elif args.action == "publish":
        res = saved.publicar(args.args[0], simular=getattr(args, "dry_run", getattr(args, "simular", False)))
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.action == "fetch":
        print(saved.traer(args.args[0]))
    else:
        listing = saved.listar()
        for item in listing:
            print(f"{item['id']}\t{item.get('nombre', '')}\t{item.get('flujo', {}).get('modo', '')}\t{', '.join(item.get('sistemas', []))}")
        if not listing:
            print("No tienes flujos guardados. Guarda el de un proyecto con \u00abuxyngraphar flujos-guardados guardar NOMBRE --repo RUTA\u00bb.")
    return 0


def cmd_shortcuts(args) -> int:
    import tool

    if getattr(args, "remove", getattr(args, "quitar", False)) or args.tipos is not None:
        types = [] if getattr(args, "remove", getattr(args, "quitar", False)) else (_lista(args.tipos) or [])
        if not getattr(args, "remove", getattr(args, "quitar", False)) and not types:
            raise ValueError("indica qu\u00e9 accesos quieres (menu, escritorio, barra) o --quitar para retirarlos todos")
        res = herramienta.cambiar_accesos(types)
        print("\n".join(res["avisos"]) or "accesos directos actualizados")
    else:
        res = herramienta.accesos()
    for item in res["disponibles"]:
        note = f"  ({item['nota']})" if not item["posible"] else ""
        print(f"{item['tipo']}\t{'creado' if item['creado'] else '-'}\t{item['etiqueta']}{note}")
    return 0


def cmd_panel(args) -> int:
    import panel
    if getattr(args, "close", False) or getattr(args, "cerrar", False):
        opened = panel.cerrar_abierto()
        print(f"Panel cerrado (puerto {opened['puerto']})." if opened else "No hay ning\u00fan panel abierto.")
        return 0
    keep = getattr(args, "keep_alive", False) or getattr(args, "mantener", False)
    welcome = getattr(args, "welcome", False) or getattr(args, "bienvenida", False)
    foreground = getattr(args, "primer_plano", False) or getattr(args, "foreground", False)
    return (panel.servir if foreground else panel.lanzar)(args.port, abrir=not args.no_open, bienvenida=welcome, mantener=keep)


def cmd_mcp(_args) -> int:
    import mcp_server
    return mcp_server.servir()


def cmd_connections(args) -> int:
    import connections
    import projects

    if args.action in ("show", "ver"):
        for conn in conexiones.resumen(proyectos.listar()):
            mark = "en este equipo" if conn["detectado"] else "no detectado"
            print(f"{conn['id']:<9} {conn['nombre']} ({mark}) \u00b7 conectado en {len(conn['proyectos'])} proyecto(s)")
        return 0
    agent = getattr(args, "agent", None) or getattr(args, "agente", None)
    project_paths = getattr(args, "projects", None) or getattr(args, "proyectos", None)
    if not agent or not project_paths:
        raise ValueError("indica el agente y al menos un proyecto")
    action_fn = conexiones.conectar if args.action in ("connect", "conectar") else conexiones.desconectar
    for res in action_fn(agent, project_paths):
        if isinstance(res, str):
            print(res)
        else:
            mcp_note = f" \u00b7 MCP en {res['mcp']}" if res["mcp"] else ""
            print(f"{res['proyecto']}: {res['instrucciones']}{mcp_note}")
    return 0


def cmd_git(args) -> int:
    import git_ignorar

    root = Path(args.repo).resolve()
    if args.action in ("ignore", "ignorar", "push", "subir"):
        res = git_ignorar.cambiar(root, args.action in ("ignore", "ignorar"), getattr(args, "untrack", getattr(args, "dejar_de_seguir", False)))
        prefix = "Listo: " if res["cambiado"] else "Ya estaba as\u00ed: "
        detail = f"git ignora {res['carpeta']}/ (bloque en {res['archivo']})" if res["ignorado"] else f"{res['carpeta']}/ se sube a git"
        print(prefix + detail)
        if res["dejados_de_seguir"]:
            print(f"{res['dejados_de_seguir']} archivo(s) dejan de seguirse en git (siguen en tu disco); haz commit para aplicarlo.")
    else:
        res = git_ignorar.estado(root)
        print(f"{res['carpeta']}/: " + ("git la ignora (no se sube)" if res["ignorado"] else "se sube a git"))
    if res["ignorado"] and res.get("seguidos"):
        print(f"Aviso: git ya segu\u00eda {res['seguidos']} archivo(s) de {res['carpeta']}/; para que dejen de subirse: "
              f"uxyngraphar git ignorar --dejar-de-seguir --repo {root}")
    if not res["git"]:
        print("(Esta carpeta a\u00fan no es un repositorio git: el ajuste se aplicar\u00e1 cuando lo sea.)")
    return 0


def _github_token() -> str | None:
    if os.environ.get("UXYNGRAPHAR_GITHUB_TOKEN"):
        return os.environ["UXYNGRAPHAR_GITHUB_TOKEN"]
    if sys.stdin.isatty():
        import getpass

        return getpass.getpass("Token de GitHub (Enter para conservar el guardado): ").strip() or None
    return sys.stdin.readline().strip() or None


def _token_help(gh_backup, repo_url: str | None, target: str) -> None:
    print("Crea el token en GitHub (ya lleva el nombre, la caducidad y el permiso \u00abContents: Read and write\u00bb):")
    print(f"  {gh_backup.url_token(repo_url, target)}")
    for step in gh_backup.PASOS_NUEVO_PAT[1:]:
        print(f"  {step}")
    print(f"  {gh_backup.AVISO_UN_REPOSITORIO}")


def cmd_backup(args) -> int:
    import github_backup as gh_backup

    target = getattr(args, "system", None) or getattr(args, "sistema", None) or gh_backup.GENERAL
    label = "general" if target == gh_backup.GENERAL else f"de \u00ab{target}\u00bb"
    if args.action in ("show", "ver"):
        cfg = gh_backup.configuracion()
        rows = ([("general", cfg["general"], cfg["estado_general"])] if cfg["general"] else []) + [
            (f"sistema {sid}", item, item.get("status")) for sid, item in cfg["sistemas"].items()
        ]
        if not rows:
            print("Sin respaldo en GitHub. Config\u00faralo: uxyngraphar respaldo configurar --repo https://github.com/tu-usuario/mis-sistemas")
        for title, item, state in rows:
            st = state or {}
            print(f"{title}: {item['repo']} \u00b7 {gh_backup.FRECUENCIAS[item['frecuencia']].lower()} \u00b7 token \u2026{item['token_final'] or '****'}")
            if st.get("resultado") == "error":
                print(f"  \u00faltimo intento con error ({st.get('intento')}): {st.get('error')}")
            elif st.get("ultimo_ok"):
                url_note = f" \u00b7 {st['url']}" if st.get("url") else ""
                print(f"  \u00faltimo respaldo: {st['ultimo_ok']}{url_note}")
        return 0
    if args.action == "token":
        _token_help(gh_backup, args.repo, target)
        return 0
    if args.action in ("configure", "configurar"):
        if not args.repo:
            raise ValueError("indica --repo https://github.com/tu-usuario/tu-repositorio")
        if not os.environ.get("UXYNGRAPHAR_GITHUB_TOKEN") and sys.stdin.isatty():
            _token_help(gh_backup, args.repo, target)
        gh_backup.guardar(target, args.repo, _github_token(), getattr(args, "frequency", None) or getattr(args, "frecuencia", None) or "cambio", getattr(args, "branch", None) or getattr(args, "rama", None) or "")
        print(f"Respaldo {label} guardado. Compruebo el acceso\u2026")
        try:
            res = gh_backup.probar(target)
        except (gh_backup.ErrorGitHub, ValueError) as exc:
            print(f"Aviso: guardado, pero la conexi\u00f3n falla: {home_mod.mensaje_de_error(exc)}", file=sys.stderr)
            return 1
        warn_note = f" {res['aviso']}" if res["aviso"] else ""
        print(f"Conexi\u00f3n correcta con {res['repo']}: puede leer y escribir.{warn_note}")
        return 0
    if args.action in ("test", "probar"):
        res = gh_backup.probar(target)
        warn_note = f" {res['aviso']}" if res["aviso"] else ""
        print(f"Conexi\u00f3n correcta con {res['repo']} (rama {res['rama']}): puede leer y escribir.{warn_note}")
        return 0
    if args.action == "remove":
        gh_backup.quitar(target)
        extra = " El sistema vuelve a ir en el respaldo general." if (getattr(args, "system", None) or getattr(args, "sistema", None)) else ""
        print(f"Respaldo {label} quitado.{extra}")
        return 0
    if args.action in ("if-due", "si-toca"):
        for res in gh_backup.si_toca():
            if not res["ok"]:
                print(f"respaldo {res['destino']}: {res['error']}", file=sys.stderr)
        return 0
    res = gh_backup.respaldar(target, "manual")
    print(f"Respaldo {label} hecho: {res['url']}" if res["commit"] else f"Respaldo {label}: sin cambios desde el \u00faltimo.")
    if res["omitidos"]:
        print(f"Omitidos por seguridad (parecen secretos o son demasiado grandes): {', '.join(res['omitidos'])}")
    return 0


def _ids_or_all(args) -> list[str]:
    """Return requested ids or all local catalog ids when --todos is set."""
    if not (getattr(args, "all", False) or getattr(args, "todos", False)) and not args.ids:
        raise ValueError(f"{args.cmd}: indica los ids de los sistemas o --todos")
    ids = [m["id"] for m in catalog.listar()] if (getattr(args, "all", False) or getattr(args, "todos", False)) else list(args.ids)
    if not ids:
        raise ValueError(f"{args.cmd} --todos: el cat\u00e1logo local est\u00e1 vac\u00edo ({catalog.catalogo()})")
    return ids


def _subparser(parser: argparse.ArgumentParser, args: argparse.Namespace) -> tuple[argparse.ArgumentParser, list[str]]:
    """Return the deepest subparser matching args and its command path."""
    path: list[str] = []
    for dest in ("cmd", "accion"):
        subs = next((a for a in parser._actions if isinstance(a, argparse._SubParsersAction)), None)  # noqa: SLF001
        name = getattr(args, dest, None)
        if subs is None or subs.dest != dest or name not in subs.choices:
            break
        parser, path = subs.choices[name], [*path, name]
    return parser, path


def _unrecognized_args(parser: argparse.ArgumentParser, args: argparse.Namespace, extra: list[str]) -> int:
    """Print targeted subcommand usage for unrecognized flags or arguments."""
    sub, path = _subparser(parser, args)
    command = " ".join(["uxyngraphar", *path])
    sub.print_usage(sys.stderr)
    kind = "opci\u00f3n desconocida" if all(s.startswith("-") for s in extra) else "opciones o argumentos no reconocidos"
    print(f"{command}: error: {kind}: {' '.join(extra)}\nLas opciones de \u00ab{command}\u00bb: {command} --help", file=sys.stderr)
    return 2


def cmd_import(args) -> int:
    import importar

    paths = [Path(o).expanduser() for o in args.origen]
    if len(paths) == 1 and paths[0].is_dir():
        files = importar.desde_carpeta(paths[0])
    elif len(paths) == 1 and paths[0].suffix.lower() == ".zip":
        files = importar.desde_zip(paths[0].read_bytes())
    else:
        files = {p.name: p.read_bytes() for p in paths}
    mode_map = {"create": "crear", "adapt": "adaptar"}
    mode = mode_map.get(args.mode, args.mode)
    res = importar.importar(files, pid=args.id, titulo=args.title, familia=args.family,
                            aplicar=not args.check, nombre_origen=paths[0].name, modo=mode)
    if args.json:
        _json(res)
        return 0
    summary_label = ("creado en " + res["ruta"]) if res["aplicado"] else "vista previa (no se cre\u00f3 nada)"
    print(f"{res['id']}: {summary_label}")
    for key, title in (("mapeados", "Colocados en su sitio"), ("fusionados", "Fusionados (tus valores mandan)"), ("conservados", "Conservados tal cual")):
        if res[key]:
            print(f"{title}:")
            for item in res[key]:
                reason = f"  ({item['motivo']})" if item["motivo"] else ""
                print(f"  {item['de']} \u2192 {item['a']}{reason}")
    if res["de_la_base"]:
        print(f"A\u00f1adidos desde la base ({len(res['de_la_base'])}): {', '.join(res['de_la_base'])}")
    for item in res["renombrados"]:
        print(f"  renombrado: {item['de']} \u2192 {item['a']}")
    for item in res["ignorados"]:
        print(f"  ignorado (archivo de sistema): {item}")
    for item in res["avisos"]:
        print(f"  aviso: {item}")
    mode_label = "adaptar un sistema existente (solo el n\u00facleo)" if res["modo"] == "adaptar" else "sistema nuevo a partir de tus archivos"
    print(f"Modo: {mode_label}\nPreservaci\u00f3n: {res['preservacion']['resumen']}")
    if res["errores"]:
        print(f"Pendiente de completar ({len(res['errores'])}); \u00abuxyngraphar generar pendientes {res['id']}\u00bb dice d\u00f3nde.")
    impl = res.get("implementado")
    if impl:
        print("Implementado \u2713" if impl["implementado"] else f"A\u00fan no implementado ({len(impl['errores'])} pendiente(s)): \u00abuxyngraphar validar {res['id']} --implementado\u00bb")
    return 0


# 1.x compatibility aliases
cmd_proyectos, cmd_flujos_guardados, cmd_accesos = cmd_projects, cmd_saved_flows, cmd_shortcuts
cmd_conexiones, _token_github, _ayuda_token, cmd_respaldo = cmd_connections, _github_token, _token_help, cmd_backup
_ids_o_todos, _subanalizador, _no_reconocidos, cmd_importar = _ids_or_all, _subparser, _unrecognized_args, cmd_import
