"""Server, session, report, and my-systems CLI command handlers."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import catalog  # noqa: E402
import specification as spec  # noqa: E402

from .cli_commands import _json, _responde_si  # noqa: E402

MUTATING_COMMANDS = {"install", "update", "remove", "detach", "undo", "index"}


def cmd_server(args) -> int:
    import artefacto
    import remote

    if args.cmd == "pack":
        for sid in _ids_o_todos(args):
            archive = artefacto.empaquetar(sid, Path(args.out))
            print(f"{archive}  sha256 {artefacto.sha256_de(archive)}")
    elif args.cmd == "search":
        found = remote.buscar(" ".join(args.text), args.family)
        if args.json:
            _json(found)
        for item in [] if args.json else found:
            latest = (item.get("versiones") or [{}])[0].get("version", item.get("version", ""))
            print(f"{item.get('editor', '')}/{item['id']}  {latest}  {item.get('titulo', '')}")
        if not found and not args.json:
            print("sin resultados")
    elif args.cmd == "info":
        card = remote.ficha(args.ref)
        if args.json:
            _json(card)
        else:
            print(f"{card['editor']}/{card['id']} \u2014 {card.get('titulo', '')}\n{card.get('descripcion', '')}")
            for ver in card.get("versiones", []):
                print(f"  {ver['version']}  motor {ver.get('motor', '')}" + ("  (retirada)" if ver.get("retirada") else ""))
            print(f"para instalar: uxyngraphar instalar {card['id']}")
    elif args.cmd == "fetch":
        for ref in args.refs:
            print(remote.traer(ref))
    elif args.cmd == "publish":
        import publishing

        ids = [m["id"] for m in catalog.listar() if not m["errores"]] if (getattr(args, "all", False) or getattr(args, "todos", False)) else args.ids
        if not ids:
            raise ValueError("indica ids o --all")
        for sid in ids:
            res = publishing.publicar_local(sid, simular=getattr(args, "dry_run", getattr(args, "simular", False)))
            if getattr(args, "dry_run", getattr(args, "simular", False)):
                print(f"{sid}: {res['id']}-{res['version']}.zip listo ({res['tamano']} bytes, sha256 {res['sha256']}); no se subi\u00f3 (--dry-run)")
                continue
            print(f"{sid}: publicado {res.get('editor', '')}/{res.get('id', sid)}@{res.get('version', '')}")
    elif args.cmd == "session":
        if args.action == "guardar":
            if not args.token:
                raise ValueError("uso: uxyngraphar sesion guardar <token>")
            print(f"token guardado en {remote.guardar_token(args.token)}")
        elif args.action == "borrar":
            print("token borrado" if remote.borrar_token() else "no hab\u00eda token guardado")
        else:
            return cmd_session_status(args)
    elif args.cmd == "login":
        return cmd_login(args)
    elif args.cmd == "logout":
        res = remote.cerrar_sesion()
        if res["borrada"]:
            suffix = "" if res["revocada"] else " (sin red: rev\u00f3cala tambi\u00e9n en la web, \u00abEquipos conectados\u00bb)"
            print("sesi\u00f3n cerrada en este equipo" + suffix)
        else:
            print("no hab\u00eda sesi\u00f3n en este equipo")
    elif args.cmd == "sync":
        return cmd_sync(args)
    elif args.cmd == "cache":
        if args.action == "limpiar":
            print(f"cach\u00e9 vaciada ({remote.limpiar_cache()} versiones)")
        else:
            cache_dir = remote.cache()
            for marker in sorted(cache_dir.glob(f"*/*/*/{remote.MARCA_COMPLETO}")) if cache_dir.is_dir() else []:
                editor, sid, version = marker.parent.relative_to(cache_dir).parts
                print(f"{editor}/{sid}@{version}")
            print(f"carpeta: {cache_dir}")
    return 0


def cmd_sync(args) -> int:
    import fuentes

    res = fuentes.sincronizar_biblioteca(None if args.json else lambda ref: print(f"tra\u00eddo: {ref}", flush=True))
    if args.json:
        _json(res)
        return 0 if not res["fallidos"] else 1
    print(f"Biblioteca: {res['total']} sistemas \u00b7 {res['descargados']} tra\u00eddos \u00b7 {len(res['al_dia'])} ya estaban")
    for skipped in res["omitidos"]:
        print(f"  omitido {skipped['ref']}: {skipped['motivo']}")
    for failed in res["fallidos"]:
        print(f"  error en {failed['ref']}: {failed['error']}", file=sys.stderr)
    if res["descargados"]:
        print("Las versiones nuevas no se aplican solas: \u00abuxyngraphar estado\u00bb en cada repo y \u00abuxyngraphar actualizar\u00bb cuando quieras.")
    return 0 if not res["fallidos"] else 1


def cmd_report(args) -> int:
    import reports

    improvement = getattr(args, "improvement", None) or getattr(args, "mejora", None)
    report_type = getattr(args, "type", None) or getattr(args, "tipo", None)
    text_arg = getattr(args, "text", None)
    dry_run = getattr(args, "dry_run", False) or getattr(args, "simular", False)
    yes = getattr(args, "yes", False) or getattr(args, "si", False)
    type_map = {
        "issue": "problema", "improvement": "mejora", "question": "duda",
        "problema": "problema", "mejora": "mejora", "duda": "duda",
    }
    proposal = None
    if improvement:
        if text_arg:
            print("error: usa --improvement o --text, no ambos", file=sys.stderr)
            return 2
        _, proposal = reports.propuesta_instalada(args.ref, improvement, Path(args.repo) if args.repo else None)
        report_type, text = "mejora", f"[{proposal.id}] " + proposal.cuerpo.strip()
    else:
        if not report_type or text_arg is None:
            print("error: indica --type y --text (o --improvement PMS-\u2026)", file=sys.stderr)
            return 2
        report_type = type_map.get(report_type, report_type)
        text = sys.stdin.read() if text_arg == "-" else text_arg
    payload = reports.armar(args.ref, report_type, text, Path(args.repo) if args.repo else None)
    if args.json and (dry_run or not yes):
        _json({"vista_previa": payload, "enviado": False})
        return 0
    if not args.json:
        print(reports.vista_previa(payload))
    if dry_run:
        print("(--dry-run: no se envi\u00f3 nada)")
        return 0
    if not yes:
        if not sys.stdin.isatty() or text_arg == "-":
            print("error: a\u00f1ade --yes para enviarlo sin preguntar", file=sys.stderr)
            return 1
        if not _responde_si("\u00bfEnviar esto al autor? [s/N] ", "a\u00f1ade --yes para enviarlo sin preguntar"):
            print("no se envi\u00f3 nada")
            return 0
    res = reports.enviar(payload)
    if proposal is not None:
        __import__("uxyn_mejoras").marcar_enviada(proposal)
    if args.json:
        _json({"vista_previa": payload, "enviado": True, **res})
    else:
        print("Ya lo hab\u00edas enviado hoy; no se duplic\u00f3." if res["repetido"] else "Enviado. El autor lo ver\u00e1 en sus sugerencias. Gracias.")
    return 0


def cmd_login(args) -> int:
    import remote
    import webbrowser

    def notify(data: dict) -> None:
        print(f"Tu c\u00f3digo: {data['codigo_usuario']}")
        print(f"Apru\u00e9balo en: {data['url_completa']}")
        opened = False
        if not args.no_open:
            try:
                opened = webbrowser.open(data["url_completa"])
            except webbrowser.Error:
                opened = False
        print("Se abri\u00f3 el navegador; " if opened else "Abre ese enlace en tu navegador; ", end="")
        print("comprueba que el c\u00f3digo coincide y pulsa \u00abAprobar\u00bb. Esperando\u2026", flush=True)

    try:
        res = remote.iniciar_sesion(args.device, notify)
    except remote.SesionRechazada as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\ncancelado", file=sys.stderr)
        return 130
    print(f"Listo: este equipo est\u00e1 conectado como @{res.get('usuario') or '?'}.")
    try:
        import fuentes

        synced = fuentes.sincronizar_biblioteca()
        print(f"Biblioteca sincronizada: {synced['descargados']} sistemas nuevos o actualizados.")
    except (remote.SinServidor, PermissionError, OSError) as exc:
        print(f"aviso: la biblioteca no se pudo sincronizar ahora ({exc})", file=sys.stderr)
    return 0


def cmd_session_status(args) -> int:
    import remote

    data = remote.sesion()
    out = {"servidor": remote.servidor(), "tipo": "ninguna", "usuario": None}
    if os.environ.get("UXYNGRAPHAR_TOKEN"):
        out["tipo"] = "variable UXYNGRAPHAR_TOKEN"
    elif data:
        out.update(tipo=data.get("tipo"), usuario=data.get("usuario"), equipo=data.get("equipo"))
        if data.get("tipo") == "session":
            try:
                me = remote.quien_soy()
                out.update(usuario=me.get("usuario"), email=me.get("email"), equipo=me.get("equipo"), valida=True)
            except PermissionError:
                out["valida"] = False
            except remote.SinServidor:
                out["valida"] = None
    if args.json:
        _json(out)
        return 0
    print(f"servidor: {out['servidor'] or '(sin red)'}")
    if out["tipo"] == "ninguna":
        print("sesi\u00f3n: ninguna  (con\u00e9ctate con: uxyngraphar iniciar-sesion)")
    elif out["tipo"] == "session":
        state = {
            True: "activa",
            False: "caducada o revocada (vuelve a ejecutar \u00abuxyngraphar iniciar-sesion\u00bb)",
            None: "sin comprobar (sin red)",
        }[out.get("valida")]
        print(f"sesi\u00f3n: @{out.get('usuario') or '?'} en \u00ab{out.get('equipo') or 'este equipo'}\u00bb \u2014 {state}")
    else:
        print(f"sesi\u00f3n: token de automatizaci\u00f3n ({out['tipo']})")
    return 0


def cmd_my_systems(args) -> int:
    import my_systems as ms

    if args.cmd == "my-systems":
        if args.json:
            _json(ms.vista())
            return 0
        lines = ms.arbol()
        print("\n".join(lines) if lines else f"Tu cat\u00e1logo local est\u00e1 vac\u00edo ({catalog.catalogo()}).")
        count = len(ms.papelera())
        if count:
            print(f"\nEn la papelera: {count} (uxyngraphar papelera)")
    elif args.cmd == "delete":
        for sid in args.ids:
            catalog.carpeta(sid)
        installed = {sid: ms.instalado_en(sid) for sid in args.ids}
        installed = {k: v for k, v in installed.items() if v}
        for sid, where in installed.items():
            print(f"aviso: {sid} est\u00e1 instalado en {', '.join(where)}; esos proyectos lo conservan (qu\u00edtalo all\u00ed si quieres).")
        if installed and not (getattr(args, "yes", False) or getattr(args, "si", False)):
            if not sys.stdin.isatty():
                raise ValueError("est\u00e1 instalado en proyectos: a\u00f1ade --yes para eliminarlo igualmente del cat\u00e1logo local")
            if not _responde_si(
                "\u00bfLo mueves a la papelera igualmente? [s/N] ",
                "est\u00e1 instalado en proyectos: a\u00f1ade --yes para eliminarlo igualmente del cat\u00e1logo local",
            ):
                print("No he tocado nada.")
                return 1
        for item in ms.eliminar(args.ids):
            print(f"{item['id']}: en la papelera ({item['entrada']}). Para recuperarlo: uxyngraphar restaurar {item['id']}")
        print("Un borrador web o lo publicado en el servidor no se tocan.")
    elif args.cmd == "trash" and args.action in ("empty", "vaciar"):
        if not (getattr(args, "yes", False) or getattr(args, "si", False)):
            raise ValueError("vaciar la papelera borra para siempre: a\u00f1ade --yes para confirmarlo")
        count = ms.vaciar(args.entrada)
        print(f"Borrado para siempre: {count} {'entrada' if count == 1 else 'entradas'} de la papelera.")
    elif args.cmd == "trash":
        entries = ms.papelera()
        if args.json:
            _json(entries)
            return 0
        for entry in entries:
            clash = "  \u00b7 ya hay otro sistema con ese id" if entry["choca"] else ""
            print(f"{entry['entrada']}  {entry['id']} {entry.get('version', '')}  {entry.get('titulo', '')}  (eliminado {entry.get('eliminado', '')[:16]}){clash}")
        print(
            "Restaurar: uxyngraphar restore <entrada|id> \u00b7 vaciar: uxyngraphar trash empty [ENTRADA] --yes"
            if entries else f"La papelera est\u00e1 vac\u00eda ({ms.carpeta_papelera()})."
        )
    elif args.cmd == "restore":
        res = ms.restaurar(ms.resolver_entrada(args.entrada))
        folder_note = f" (carpeta \u00ab{res['carpeta']}\u00bb)" if res.get("carpeta") else ""
        print(f"{res['id']}: de vuelta en el cat\u00e1logo{folder_note}")
    elif args.cmd == "duplicate":
        res = ms.duplicar(args.id, args.nuevo_id, args.title)
        print(f"{res['id']}: copia de {args.id} con prefijos {', '.join(res['prefijos'].values()) or '(sin fichas)'}")
        if res["frases_quitadas"]:
            print(f"Frases de activaci\u00f3n que no se copian porque chocar\u00edan con {args.id}: {', '.join(res['frases_quitadas'])}")
    elif args.cmd == "rename":
        res = ms.renombrar(args.id, args.title, args.nuevo_id)
        if not res["anterior"]:
            print(f"{args.id}: t\u00edtulo cambiado a \u00ab{res['titulo']}\u00bb")
        else:
            print(f"{res['id']}: nombre nuevo de {args.id}; el anterior est\u00e1 en la papelera ({res['anterior']['entrada']}).")
            print("Los proyectos que ten\u00edan instalado el anterior lo conservan con su id hasta que instales el nuevo;"
                  " un borrador web o lo publicado siguen con el id anterior.")
    elif args.cmd in ("archive", "unarchive"):
        ms.archivar(args.ids, args.cmd == "archive")
        for sid in args.ids:
            is_local = spec.base.tiene_manifiesto(catalog.catalogo() / sid)
            if args.cmd == "unarchive":
                print(f"{sid}: de vuelta en el Taller")
            elif is_local:
                print(f"{sid}: archivado: ya no sale en el Taller (sigue en tu cat\u00e1logo y en tus proyectos)")
            else:
                print(f"{sid}: olvidado en el Taller de este equipo (no est\u00e1 en tu cat\u00e1logo local; "
                      "un borrador web o lo publicado no se tocan)")
    return 0


from .cli_device import _ids_o_todos  # noqa: E402
import remote
remoto = remote

# 1.x compatibility aliases
CAMBIAN = MUTATING_COMMANDS
cmd_servidor = cmd_server
cmd_sincronizar = cmd_sync
cmd_reportar = cmd_report
cmd_iniciar_sesion = cmd_login
cmd_sesion_ver = cmd_session_status
cmd_mis_sistemas = cmd_my_systems
