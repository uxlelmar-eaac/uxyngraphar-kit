#!/usr/bin/env python3
"""Comandos de sistemas de uxyngraphar (los expone `uxyngraphar.py`).

Catálogo (aquí se crean y editan los sistemas):
  catalogo                                   lista los sistemas del catálogo y si validan
  crear <id> --titulo "…" --familia <f> [--descripcion "…"] [--piezas a,b] [--json]  sistema nuevo: núcleo + piezas (NOMENCLATURA.md)
  generar plantilla [--id X] [--familia F]   especificación JSON de partida para un sistema completo (GENERADOR.md)
  generar desde <spec.json|-> [--aplicar] [--json]   sistema completo desde la especificación (por defecto simula)
  generar pendientes <id> [--json]           qué le falta a un sistema (archivo:línea) y la siguiente acción
  validar [<id>…] [--completitud] [--json]   valida sistemas del catálogo; --completitud: piezas que tiene y que le faltan
  pieza <id> agregar|quitar <pieza>          añade una pieza estándar desde _base o la retira (y actualiza el manifiesto)
  extension <id> declarar <carpeta> <frase> [--json]   declara una carpeta propia en «extensiones» (no la toca)
  indice-sistema [<id>…]                     regenera el bloque de entrada del README de cada sistema
  nomenclatura                               status heredados del catálogo pendientes de pasar al vocabulario
  nomenclatura migrar [--repo RUTA] [--aplicar]   fichas de un proyecto al vocabulario de NOMENCLATURA.md (por defecto simula)
  version <id> mayor|menor|parche [--nota "…"]   sube la versión en el catálogo y añade su entrada al CHANGELOG.md
  construir <id>…|--todos --destino DIR      construye sistemas portátiles (con scripts/uxyn de _base e integridad.uxyn.json)
  sincronizar-comun                          copia scripts/uxyn de _base en cada sistema (copias locales, no versionadas)
  empaquetar <id>…|--todos --destino DIR     artefacto de cada sistema (<id>-<version>.zip reproducible, el que se publica)

Mis sistemas (los de tu catálogo local; nada de esto toca el servidor ni lo publicado):
  mis-sistemas [--json]                      tus sistemas por carpetas (las carpetas se organizan en el panel)
  eliminar <id>… [--si]                      los mueve a la papelera (recuperables); avisa si están instalados en proyectos
  papelera [vaciar [ENTRADA] --si] [--json]  lo que hay en la papelera; vaciar: lo borra para siempre
  restaurar <entrada|id>                     devuelve un sistema de la papelera al catálogo (y a su carpeta)
  duplicar <id> <nuevo-id> --titulo "…"      copia con otro id (prefijos de fichas nuevos)
  renombrar <id> [<nuevo-id>] --titulo "…"   cambia el título; con otro id, crea el nuevo y el anterior va a la papelera
  archivar <id>… · desarchivar <id>…         los oculta del Taller (o los devuelve) sin borrar nada

Creador (borradores de la web ↔ catálogo local; CREADOR en GENERADOR.md):
  creador borradores [--json]                tus borradores del Creador web y si ya están en este equipo
  creador bajar <borrador> [--conservar web|local] [--json]   trae el borrador al catálogo local
  creador subir <id> [--conservar web|local] [--json]         sube el sistema del catálogo local a su borrador web
                                             (ante un conflicto muestra las diferencias y no toca nada sin --conservar)
  creador modelos [--json]                   IA de este equipo: Ollama, LM Studio y tus suscripciones (Claude Code, Codex, Copilot, Qwen)
  creador validar|nuevo|desde-spec|empaquetar --dir DIR …   puente del servidor: un sistema suelto en DIR (JSON)

Servidor de sistemas de gobernanza (el instalador llega vacío: los sistemas se buscan y se traen de aquí):
  buscar [TEXTO] [--familia F] [--json]      busca en el servidor (sin red, en el último índice guardado)
  info <[editor/]id[@X.Y.Z]> [--json]        ficha de un sistema del servidor y sus versiones
  traer <[editor/]id[@X.Y.Z]>…               lo descarga a la caché local (luego «instalar» lo usa sin red)
  publicar <id>…|--todos [--simular]         sube la versión del catálogo local al servidor (necesita sesión)
  iniciar-sesion [--equipo NOMBRE] [--no-abrir]   conecta este equipo con tu cuenta (apruebas el código en la web)
  cerrar-sesion                              desconecta este equipo (y revoca la sesión en el servidor)
  sesion ver|guardar <token>|borrar          quién eres en este equipo; guardar: token de automatización (CI)
  sincronizar [--json]                       trae a la caché tu biblioteca (lo obtenido, comprado y tuyo); no toca los repos
  cache [limpiar]                            sistemas traídos y el índice guardado
  reportar <[editor/]id> --tipo problema|mejora|duda --texto "…"|- [--repo RUTA] [--si|--simular] [--json]
                                             cuenta al autor qué falla o falta (enseña antes lo que se envía)

Repo (RUTA = raíz de la app; por defecto, el directorio actual):
  instalar <id>… [--repo RUTA] [--base id]   instala en RUTA/.uxyngraphar/sistemas-de-gobernanza/<id>/ (--base: se aplica en cada pedido)
  actualizar [<id>…] [--repo RUTA] [--forzar] actualiza o repara; nunca toca .uxyngraphar/trabajo/
  quitar <id> [--repo RUTA] [--con-trabajo]  quita el sistema (y su trabajo solo si se pide)
  estado [--repo RUTA]                       instalados, versiones, integridad, actualizaciones
  verificar [--repo RUTA] [--segundos N] [--formato texto|json] [--trabajos N]   verificaciones de cada sistema
                                             (0 bien, 1 problemas, 2 error de ejecución; límite por defecto: 300 s)
  indice [--repo RUTA]                       regenera indice.uxyn.md, el bloque de AGENTES.md y flujo.uxyn.json si falta
  andamiar <id> [<variante> --nombre N] [--repo RUTA] [--aplicar]   andamiaje del sistema en el proyecto (simula; nunca sobrescribe)
  flujo [--repo RUTA] [--modo M] [--leer a,b] [--trabajar-con id|-] [--secuencia a,b]   ver o cambiar flujo.uxyn.json (persona)
  flujo listar-presets|guardar-como NOMBRE|activar ID|borrar ID [--repo RUTA] [--descripcion T]
                                             presets del proyecto (.uxyngraphar/flujos/); activar escribe el flujo.uxyn.json activo
  grupos [guardar NOMBRE RUTA…|borrar NOMBRE|actualizar NOMBRE|verificar NOMBRE|matriz NOMBRE|aplicar-flujo NOMBRE ID]
                                             repos que forman un sistema y se gestionan a la vez
  completado bash|zsh|fish|powershell        script de autocompletado (añádelo al perfil de tu shell)
  diagnostico [--json] [--anonimizar] [--sin-red]   informe del equipo y de los proyectos (para entender o pegar en una incidencia)
  integracion [agregar|quitar workflow|precommit] [--repo RUTA]   workflow de CI y gancho pre-commit de «verificar» (opcionales)
  deshacer [--repo RUTA] [--lista] [--respaldo NOMBRE]   devuelve el proyecto a antes del último cambio (o del elegido)
  retirar [--repo RUTA] [--con-trabajo]      quita uxyngraphar del proyecto (el trabajo propio se conserva)
  git [ignorar|subir] [--repo RUTA] [--dejar-de-seguir]   subir o no la carpeta .uxyngraphar/ a git (sin acción: cómo está)

Este equipo:
  proyectos [agregar RUTA…|quitar RUTA [--todo] [--si]|buscar RUTA]   proyectos que gestiona el panel
                                             quitar: solo de la lista; con --todo retira además lo que puso uxyngraphar
  flujos-guardados [guardar NOMBRE --repo RUTA|aplicar ID RUTA…|borrar ID|exportar ID|importar ARCHIVO|publicar ID|traer EDITOR/FLUJO]   flujos reutilizables y publicables
  respaldo [ver|token|configurar|probar|ahora|quitar] [--sistema ID] [--repo URL] [--frecuencia cambio|diaria|semanal|manual]
                                             respaldo en GitHub de tus sistemas y flujos (token: se pide o UXYNGRAPHAR_GITHUB_TOKEN)
  accesos [menu,escritorio,barra|--quitar]   accesos directos al panel (sin argumentos: los disponibles)
  panel [--puerto N] [--no-abrir] [--mantener] [--primer-plano] [--cerrar]   panel del navegador, independiente de la terminal
                                             (se cierra solo sin pestañas abiertas; --cerrar lo cierra)
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import path_motor  # noqa: E402,F401

import kit_home as home_mod  # noqa: E402
import catalog  # noqa: E402
import generator  # noqa: E402
import generate  # noqa: E402
import remote  # noqa: E402
import repo  # noqa: E402
import transaction  # noqa: E402

from .cli_parser import analizador, build_parser  # noqa: E402, F401
from .cli_commands import (  # noqa: E402, F401
    CON_REPO, _implementado, _imprimir_pendientes, _json, _lista, _repo_inexistente, _responde_si,
    cmd_andamiar, cmd_creador, cmd_estado, cmd_flujo, cmd_generar, cmd_grupos, cmd_test, cmd_validar, cmd_verificar, cmd_vocabulario,
)
from .cli_device import (  # noqa: E402, F401
    _ayuda_token, _ids_o_todos, _no_reconocidos, _subanalizador, _token_github,
    cmd_accesos, cmd_conexiones, cmd_flujos_guardados, cmd_git, cmd_importar, cmd_mcp, cmd_panel, cmd_proyectos, cmd_respaldo,
)
from .cli_server import (  # noqa: E402, F401
    CAMBIAN, cmd_iniciar_sesion, cmd_mis_sistemas, cmd_reportar, cmd_servidor, cmd_sesion_ver, cmd_sincronizar,
)
from .cli_process import (  # noqa: E402, F401
    cmd_area, cmd_close_check, cmd_inbox, cmd_instruction, cmd_linker, cmd_plan,
    cmd_question, cmd_session_state, cmd_tool,
)

import audit  # noqa: E402
auditoria = audit
import uninstall  # noqa: E402
desinstalacion = uninstall
import diagnostics  # noqa: E402
diagnostico = diagnostics
import integration  # noqa: E402
integracion = integration
import vocabulary  # noqa: E402
vocabulario = vocabulary

NO_AUTO_BACKUP = {
    "backup", "mcp", "panel", "completion", "version", "autoactualizar", "usar", "reparar", "desinstalar",
}


def main(argv: list[str] | None = None) -> int:
    import cli_aliases

    argv = list(sys.argv[1:] if argv is None else argv)
    _lang, argv = cli_aliases.extract_lang_flag(argv)
    if _lang:
        import i18n
        i18n.set_lang(_lang)
    argv = cli_aliases.normalize_argv(argv)
    parser = build_parser()
    if argv and not argv[0].startswith("-") and argv[0] not in parser.comandos:
        import difflib

        import cli_aliases
        pool = list(parser.comandos) + list(cli_aliases.ALL_ES_TO_EN)
        similar = difflib.get_close_matches(argv[0], pool, n=3)
        hint = f"; \u00bfquisiste decir {' o '.join(similar)}?" if similar else ""
        print(f"error: comando desconocido \u00ab{argv[0]}\u00bb{hint}\nLa lista de comandos: uxyngraphar --help", file=sys.stderr)
        return 2
    args, unknown = parser.parse_known_args(argv)
    if unknown:
        return _no_reconocidos(parser, args, unknown)
    action = (
        "naming migrate" if args.cmd == "naming" and getattr(args, "action", None) == "migrate" and args.apply
        else "flow" if args.cmd == "flow" and (
            args.mode or args.read or args.sequence or args.work_with
            or getattr(args, "flow_action", None) in ("save-as", "activate", "delete")
        )
        else f"git {args.action}" if args.cmd == "git" and args.action != "show"
        else args.cmd if args.cmd in CAMBIAN else ""
    )
    try:
        return _with_audit(args, action)
    finally:
        if args.cmd not in NO_AUTO_BACKUP and not args.cmd.startswith("_"):
            __import__("respaldo_github").lanzar_en_fondo()


def _with_audit(args, action: str) -> int:
    if not action:
        return _dispatch(args)
    import audit

    project = str(Path(args.repo).resolve()) if getattr(args, "repo", None) else ""
    ids = list(getattr(args, "ids", None) or ([args.id] if getattr(args, "id", None) else []))
    try:
        code = _dispatch(args)
    except BaseException as exc:
        auditoria.registrar(action, project, ids, error=f"{type(exc).__name__}: {exc}")
        raise
    auditoria.registrar(action, project, ids, error="" if code == 0 else f"c\u00f3digo {code}")
    return code


def _dispatch(args) -> int:
    missing = _repo_inexistente(args)
    if missing:
        print(f"error: {missing}", file=sys.stderr)
        return 2 if args.cmd == "verify" else 1
    try:
        if args.cmd in ("catalog", "validate"):
            return cmd_validar(args)
        if args.cmd == "test":
            return cmd_test(args)
        if args.cmd == "create":
            path = catalog.crear(
                args.id, args.title, args.description,
                familia=args.family, piezas=_lista(args.pieces), editor=getattr(args, "editor", None),
            )
            if args.json:
                pend = generator.pendientes(args.id)
                _json({"ruta": str(path), "pending": pend, "pendientes": pend, "id": args.id})
            else:
                print(path)
                print(f"Rellena los marcadores {{{{\u2026}}}}; \u00abuxyngraphar generar pendientes {args.id}\u00bb dice d\u00f3nde y qu\u00e9 sigue.")
        elif args.cmd == "import":
            return cmd_importar(args)
        elif args.cmd == "piece":
            action_fn = catalog.agregar_pieza if args.action == "add" else catalog.quitar_pieza
            piece = getattr(args, "piece", getattr(args, "pieza", None))
            errors = action_fn(args.id, piece)
            verb = "agregada" if args.action == "add" else "quitada"
            print(f"{args.id}: pieza \u00ab{piece}\u00bb {verb}" + "".join(f"\n  pendiente: {e}" for e in errors))
        elif args.cmd == "extension":
            errors = catalog.declarar_extension(args.id, args.carpeta, args.frase)
            clean_folder = args.carpeta.strip().strip("/")
            if args.json:
                _json({"id": args.id, "carpeta": clean_folder, "errores": errors})
            else:
                print(f"{args.id}: \u00ab{clean_folder}\u00bb declarada en \u00abextensiones\u00bb"
                      + "".join(f"\n  pendiente: {e}" for e in errors))
        elif args.cmd == "system-index":
            for sid in args.ids or [m["id"] for m in catalog.listar()]:
                state = "README actualizado" if catalog.indice_sistema(sid) else "al d\u00eda"
                print(f"{sid}: {state}")
        elif args.cmd == "naming" and args.action == "migrate":
            return cmd_vocabulario(args)
        elif args.cmd == "naming":
            legacy = [(m["id"], h) for m in catalog.listar() for h in m["heredados"]]
            for sid, item in legacy:
                print(f"{sid}: {item}")
            if not legacy:
                import i18n

                print(i18n.t("cli.out.naming_clean", domain="cli"))
        elif args.cmd == "sync-shared":
            import i18n

            changed = catalog.sincronizar_comun()
            print(
                i18n.t("cli.out.sync_shared_done", domain="cli", items=", ".join(changed)) if changed
                else i18n.t("cli.out.sync_shared_clean", domain="cli")
            )
        elif args.cmd == "version":
            print(catalog.versionar(args.id, args.nivel, nota=args.note))
        elif args.cmd in ("my-systems", "delete", "trash", "restore", "duplicate", "rename", "archive", "unarchive"):
            return cmd_mis_sistemas(args)
        elif args.cmd == "build":
            for sid in _ids_o_todos(args):
                print(catalog.construir(sid, Path(args.out)))
        elif args.cmd in ("pack", "search", "info", "fetch", "publish", "session", "cache",
                          "login", "logout", "sync"):
            return cmd_servidor(args)
        elif args.cmd == "install":
            import i18n

            installed = repo.instalar(Path(args.repo), args.ids, sistema_base=args.base)
            base_note = f" \u00b7 sistema base: {args.base}" if args.base else ""
            print(i18n.t("cli.out.installed", domain="cli", items=", ".join(installed)) + base_note)
        elif args.cmd == "update":
            import i18n
            import vocabulary

            done = repo.actualizar(Path(args.repo), args.ids or None, forzar=args.force)
            print(i18n.t("cli.out.updated", domain="cli", items=", ".join(done) or i18n.t("cli.out.nothing_to_update", domain="cli")))
            pending = vocabulario.pendientes(Path(args.repo).resolve())
            if pending:
                print(f"aviso: {pending} fichas usan status que los sistemas ya no tienen; para pasarlas al vocabulario nuevo:\n"
                      f"  uxyngraphar naming migrate --repo {Path(args.repo).resolve()}   (simula; a\u00f1ade --apply)")
        elif args.cmd == "remove":
            import i18n

            repo.quitar(Path(args.repo), args.id, args.with_work)
            suffix = i18n.t("cli.out.removed_with_work" if args.with_work else "cli.out.removed_keep_work", domain="cli")
            print(i18n.t("cli.out.removed", domain="cli", id=args.id) + suffix)
        elif args.cmd == "index":
            generate.regenerar(Path(args.repo).resolve())
            print(generate.indice(Path(args.repo).resolve()))
        elif args.cmd == "groups":
            return cmd_grupos(args)
        elif args.cmd == "completion":
            import completion

            print(completion.script(args.shell), end="")
        elif args.cmd == "diagnostics":
            import diagnostics

            data = diagnostico.informe(red=not args.offline)
            data = diagnostico.anonimizar(data) if args.anonymize else data
            _json(data) if args.json else print(diagnostico.texto(data), end="")
        elif args.cmd == "integration":
            import integration

            root = Path(args.repo).resolve()
            if args.action and not args.tipo:
                raise ValueError("indica workflow o precommit")
            if args.action == "add":
                print(f"a\u00f1adido: {integracion.agregar(root, args.tipo)}")
            elif args.action == "remove":
                print("quitado" if integracion.quitar(root, args.tipo) else "no estaba (o no es de uxyngraphar)")
            else:
                for kind, present in integracion.estado(root).items():
                    print(f"{kind}\t{'puesto' if present else '-'}")
        elif args.cmd == "undo":
            root = Path(args.repo).resolve()
            if getattr(args, "list", getattr(args, "list_flag", False)):
                backups = transaction.listar(root)
                for bkp in backups:
                    print(f"{bkp['nombre']}\t{bkp['fecha']}\tantes de: {bkp['motivo']}")
                if not backups:
                    import i18n

                    print(i18n.t("cli.out.no_undo", domain="cli", root=root))
                return 0
            res = transaction.deshacer(root, args.backup)
            print(f"deshecho: {res['motivo']} ({res['fecha']}); para volver a como estaba: uxyngraphar deshacer --repo {root}")
        elif args.cmd == "detach":
            import uninstall
            import i18n

            res = desinstalacion.retirar_de_proyecto(args.repo, args.with_work)
            print(i18n.t("cli.out.detached", domain="cli"))
            for item in res["hechos"]:
                print(f"  {item}")
            if not args.with_work:
                print(i18n.t("cli.out.work_kept", domain="cli"))
        else:
            handlers = {
                "generate": cmd_generar, "creator": cmd_creador, "report": cmd_reportar, "status": cmd_estado,
                "verify": cmd_verificar, "flow": cmd_flujo, "scaffold": cmd_andamiar, "panel": cmd_panel,
                "projects": cmd_proyectos, "mcp": cmd_mcp, "connections": cmd_conexiones, "git": cmd_git,
                "backup": cmd_respaldo, "saved-flows": cmd_flujos_guardados, "shortcuts": cmd_accesos,
                "linker": cmd_linker, "plan": cmd_plan,
                "instruction": cmd_instruction, "question": cmd_question,
                "session-state": cmd_session_state, "verify-close": cmd_close_check,
                "pending": cmd_inbox, "tool": cmd_tool, "area": cmd_area,
            }
            return handlers[args.cmd](args)
    except (ValueError, FileNotFoundError, FileExistsError, transaction.ProyectoOcupado,
            remote.SinServidor, remote.NoEncontrado, OSError) as exc:
        _print_error(exc)
        return 1
    return 0


def _print_error(exc: BaseException) -> None:
    """Print `error: ...` with next-step hints (known message + AI setup) when applicable."""
    import error_hints
    import local_ai

    message = home_mod.mensaje_de_error(exc)
    print(f"error: {message}", file=sys.stderr)
    pista, doc = error_hints.hint_for(message)
    if pista:
        print(f"pista: {pista}", file=sys.stderr)
        if doc:
            print(f"más: {doc}", file=sys.stderr)
    hint = local_ai.ayuda_sin_ia(message)
    if hint:
        print(hint, file=sys.stderr)


# 1.x compatibility aliases
SIN_RESPALDO_AUTO = NO_AUTO_BACKUP
_con_auditoria, _main, _imprimir_error = _with_audit, _dispatch, _print_error

if __name__ == "__main__":
    raise SystemExit(main())
