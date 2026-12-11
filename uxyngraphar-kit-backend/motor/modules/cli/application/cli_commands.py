"""Core CLI command handlers for uxyngraphar."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import scaffolding  # noqa: E402
import kit_home as home_mod  # noqa: E402
import catalog  # noqa: E402
import generator  # noqa: E402
import generate  # noqa: E402
import repo  # noqa: E402

REPO_REQUIRED_COMMANDS = {
    "install", "update", "remove", "status", "verify", "index", "flow",
    "detach", "undo", "scaffold", "integration", "linker", "plan",
}


def _parse_csv(text: str | None) -> list[str] | None:
    return None if text is None else [item.strip() for item in text.split(",") if item.strip()]


def _missing_repo_error(args) -> str:
    """Return error message if the command's --repo does not exist as a directory."""
    needed = (
        args.cmd in REPO_REQUIRED_COMMANDS
        or (args.cmd == "naming" and args.action == "migrate")
        or (args.cmd == "saved-flows" and args.action in ("save", "guardar"))
    )
    path = Path(str(getattr(args, "repo", "") or ".")).expanduser()
    if not needed or os.path.isdir(path):
        return ""
    return f"no existe la carpeta del proyecto: {path}" + (" (es un archivo)" if os.path.isfile(path) else "")


_FLOW_MODE_EN_TO_ES = {
    "manual": "manual",
    "read_by_default": "leer_por_defecto",
    "work_with": "trabajar_con",
    "sequence": "secuencia",
    "leer_por_defecto": "leer_por_defecto",
    "trabajar_con": "trabajar_con",
    "secuencia": "secuencia",
}


def cmd_flow(args) -> int:
    root = Path(args.repo).resolve()
    generate.flujo_inicial(root)
    action = getattr(args, "flow_action", None) or None
    if action == "list-presets":
        presets = generate.listar_flujos_proyecto(root)
        if not presets:
            print("(sin presets de flujo en este proyecto; guarda uno con \u00abuxyngraphar flujo guardar-como NOMBRE\u00bb)")
            return 0
        for item in presets:
            mark = "*" if item.get("activo") else "-"
            print(f"{mark}\t{item['id']}\t{item.get('nombre', '')}\t{item.get('flujo', {}).get('modo', '')}")
        return 0
    if action == "save-as":
        if not args.nombre_o_id:
            raise ValueError("flow save-as NAME")
        fid = generate.guardar_flujo_proyecto(
            root, args.nombre_o_id, getattr(args, "description", None) or getattr(args, "descripcion", "") or "",
        )
        print(fid)
        return 0
    if action == "activate":
        if not args.nombre_o_id:
            raise ValueError("flow activate ID")
        flow = generate.activar_flujo_proyecto(root, args.nombre_o_id)
        print(json.dumps(flow, ensure_ascii=False, indent=2))
        return 0
    if action == "delete":
        if not args.nombre_o_id:
            raise ValueError("flow delete ID")
        generate.borrar_flujo_proyecto(root, args.nombre_o_id)
        print(f"preset deleted: {args.nombre_o_id}")
        return 0
    flow = generate.leer_flujo(root)
    mode = getattr(args, "mode", None) or getattr(args, "modo", None)
    mode_es = _FLOW_MODE_EN_TO_ES.get(mode, mode) if mode else None
    read = getattr(args, "read", None) or getattr(args, "leer", None)
    sequence = getattr(args, "sequence", None) or getattr(args, "secuencia", None)
    work_with = getattr(args, "work_with", None)
    if work_with is None:
        work_with = getattr(args, "trabajar_con", None)
    changes = {
        "modo": mode_es,
        "leer_por_defecto": _parse_csv(read),
        "secuencia": _parse_csv(sequence),
    }
    if work_with is not None:
        changes["trabajar_con"] = None if work_with == "-" else work_with
    changes = {k: v for k, v in changes.items() if v is not None}
    if changes:
        errors = generate.guardar_flujo(root, {**{k: v for k, v in flow.items() if k != "preset"}, **changes})
        if errors:
            print("flujo.uxyn.json no cambi\u00f3:\n  " + "\n  ".join(errors), file=sys.stderr)
            return 1
        flow = generate.leer_flujo(root)
    print(json.dumps(flow, ensure_ascii=False, indent=2))
    return 0


def cmd_status(args) -> int:
    rows = repo.estado(Path(args.repo).resolve())
    if not rows:
        print("(sin sistemas instalados)")
    for row in rows:
        mark = "\u00edntegro" if row["integro"] else "ALTERADO"
        extra = f" \u2192 {row['catalogo']} disponible" if row["actualizable"] else ""
        if row.get("recibo_roto"):
            extra += " (recibo)"
        print(f"{row['id']}\t{row['version']}\t{mark}{extra}")
    return 1 if any(not row["integro"] for row in rows) else 0


def cmd_verify(args) -> int:
    root = Path(args.repo).resolve()
    results = repo.verificar(root, getattr(args, "seconds", getattr(args, "segundos", None)), max(1, args.jobs))
    code = repo.codigo_verificacion(results)
    if args.format == "json":
        _print_json({"formato": 1, "repo": str(root), "codigo": code, "resultados": results})
        return code
    if not results:
        print("No hay nada que verificar: ning\u00fan sistema instalado en este proyecto declara verificaciones.")
    for item in results:
        print(f"[{'ok' if item['codigo'] == 0 else 'FALLA'}] {item['sistema']} \u00b7 {item['verificacion']}\n{item['salida']}\n")
    return code


def cmd_test(args) -> int:
    """Run unittest suites inside `pruebas/` for catalog or repo-installed systems."""
    import subprocess

    targets: list[tuple[str, Path]] = []
    if args.repo:
        base_dir = Path(args.repo).resolve() / ".uxyngraphar" / "sistemas-de-gobernanza"
        if args.ids:
            for sid in args.ids:
                folder = base_dir / sid
                if not folder.is_dir():
                    raise FileNotFoundError(f"sistema «{sid}» no instalado en {base_dir}")
                targets.append((sid, folder))
        elif base_dir.is_dir():
            for folder in sorted(base_dir.iterdir()):
                if folder.is_dir() and (folder / "pruebas").is_dir():
                    targets.append((folder.name, folder))
    elif args.ids:
        for sid in args.ids:
            folder = catalog.system_dir(sid)
            targets.append((sid, folder))
    else:
        for item in catalog.listar():
            folder = catalog.system_dir(item["id"])
            if (folder / "pruebas").is_dir():
                targets.append((item["id"], folder))

    results: list[dict] = []
    failed = 0
    for sid, folder in targets:
        tests_dir = folder / "pruebas"
        if not tests_dir.is_dir():
            results.append({"id": sid, "ok": True, "omitido": True, "motivo": "sin carpeta pruebas/"})
            if not args.json:
                print(f"{sid}: sin carpeta pruebas/ (omitido)")
            continue
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", str(tests_dir), "-t", str(tests_dir)],
            capture_output=True,
            text=True,
        )
        ok = proc.returncode == 0
        if not ok:
            failed += 1
        output = (proc.stdout + "\n" + proc.stderr).strip()
        results.append({"id": sid, "ok": ok, "codigo": proc.returncode, "salida": output})
        if not args.json:
            status = "OK" if ok else "FALLÓ"
            print(f"{sid}: {status}")
            if not ok and output:
                print(output, file=sys.stderr)

    if args.json:
        _json({"resultados": results, "ok": failed == 0, "total": len(results), "fallidos": failed})
    elif not targets:
        print("No se encontraron sistemas con pruebas/ para ejecutar.")
    return 1 if failed else 0


def cmd_scaffold(args) -> int:
    root = Path(args.repo).resolve()
    if not args.variante:
        variants = scaffolding.variantes(root, args.id)
        for name, info in variants.items():
            print(f"{name}\t{info['destino']}\t{info['descripcion']}")
        if not variants:
            print(f"\u00ab{args.id}\u00bb no trae andamiaje: no hay variantes que crear en el proyecto.")
        return 0
    if not args.name:
        print("error: falta --name", file=sys.stderr)
        return 1
    if not (getattr(args, "apply", False) or getattr(args, "aplicar", False)):
        for rel, exists in scaffolding.simular(root, args.id, args.variante, args.name):
            verb = "existe, se omitir\u00eda" if exists else "crear\u00eda"
            print(f"{verb}: {rel}")
        print("(simulaci\u00f3n: a\u00f1ade --apply para crear)")
        return 0
    created, skipped = scaffolding.aplicar(root, args.id, args.variante, args.name)
    print("\n".join([*(f"creado: {r}" for r in created), *(f"omitido (ya existe): {r}" for r in skipped)]) or "(nada que crear)")
    return 0


def _confirm_yes(prompt: str, no_answer_error: str) -> bool:
    """Prompt [s/N]; raise ValueError(no_answer_error) on EOF."""
    try:
        return input(prompt).strip().lower() in ("s", "si", "s\u00ed")
    except EOFError:
        print()
        raise ValueError(no_answer_error) from None


def _print_json(data) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def _print_pending(report: dict) -> None:
    estado = "listo para publicar" if report.get("publicable") else "listo (falta la compuerta «implementado» para publicar)" if report["listo"] else "pendiente"
    print(f"{report['id']}: {estado}")
    for err in report["errores"]:
        print(f"  error: {err}")
    for item in report["marcadores"]:
        print(f"  rellenar {item['archivo']}:{item['linea']}  {item['marcador']}")
    gate = report.get("implementado") or {}
    if not gate.get("implementado"):
        for err in gate.get("errores") or []:
            print(f"  para publicar: {err}")
    for piece in report["faltan_recomendadas"]:
        print(f"  pieza recomendada: {piece}")
    for warning in report["avisos"]:
        print(f"  aviso: {warning}")
    print(f"siguiente: {report['siguiente']}")


def cmd_generate(args) -> int:
    if args.action in ("template", "plantilla"):
        _print_json(generator.plantilla_spec(args.id, args.family))
        return 0
    if args.action == "pending":
        report = generator.pendientes(args.id)
        _print_json(report) if args.json else _print_pending(report)
        return 0 if report["listo"] else 1
    spec_path = getattr(args, "spec", None) or getattr(args, "especificacion", None)
    raw = sys.stdin.read() if spec_path == "-" else Path(spec_path).read_text(encoding="utf-8")
    try:
        spec_data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"la especificaci\u00f3n {home_mod.mensaje_de_error(exc)}") from exc
    res = generator.desde_spec(spec_data, aplicar=getattr(args, "apply", getattr(args, "aplicar", False)))
    if args.json:
        _print_json(res)
    else:
        for err in res["errores"]:
            print(f"error: {err}")
        for warning in res["avisos"]:
            print(f"aviso: {warning}")
        if res["errores"]:
            print("No se gener\u00f3 nada: corrige la especificaci\u00f3n y vuelve a ejecutar.")
        elif res["aplicado"]:
            print(f"creado: {res['ruta']}\nsiguiente: uxyngraphar generar pendientes {res['id']}")
        else:
            print("\n".join(f"crear\u00eda: {res['id']}/{x}" for x in res["archivos"]))
            print("(simulaci\u00f3n: a\u00f1ade --apply para crearlo)")
    return 1 if res["errores"] else 0


from .cli_commands_creator import cmd_creador, cmd_creator  # noqa: E402, F401
import vocabulary
vocabulario = vocabulary


def _check_implemented(sid: str) -> dict:
    import implementado

    return implementado.evaluar(catalog.carpeta(sid))


def cmd_validate(args) -> int:
    rows = [m for m in catalog.listar() if args.cmd == "catalog" or not args.ids or m["id"] in args.ids]
    require_impl = bool(getattr(args, "implemented", False) or getattr(args, "implementado", False))
    impl_map = {m["id"]: _check_implemented(m["id"]) for m in rows}
    failed = any(m["errores"] for m in rows) or (require_impl and any(not r["implementado"] for r in impl_map.values()))
    if getattr(args, "json", False):
        _print_json([
            {
                "id": m["id"], "version": m["version"], "titulo": m["titulo"],
                "errores": m["errores"], "avisos": m.get("avisos", []),
                "compuertas": _gates_summary(m, impl_map[m["id"]]),
                **({"completitud": catalog.completitud(m["id"])} if getattr(args, "completeness", getattr(args, "completitud", False)) else {}),
                **({"implementado": impl_map[m["id"]]} if require_impl else {}),
            }
            for m in rows
        ])
        return 1 if failed else 0
    requested = [] if args.cmd == "catalog" else list(args.ids or [])
    unknown = [sid for sid in requested if sid not in {m["id"] for m in rows}]
    if unknown:
        print(f"no est\u00e1n en el cat\u00e1logo local: {', '.join(unknown)} (m\u00edralos con: uxyngraphar catalogo)", file=sys.stderr)
    if not rows and not requested:
        print("El cat\u00e1logo local est\u00e1 vac\u00edo: crea un sistema con \u00abuxyngraphar create <id> --title \u2026 --family \u2026\u00bb "
              "o trae uno con \u00abuxyngraphar creator pull <borrador>\u00bb.")
    for item in rows:
        err_part = "" if not item["errores"] else "\n  ERRORES:" + "".join(f"\n    - {e}" for e in item["errores"])
        warn_part = "".join(f"\n  aviso: {x}" for x in item.get("avisos", []))
        ver_str = item.get("version") or "\u2014"
        title_str = item.get("titulo") or "(sin t\u00edtulo)"
        print(f"{item['id']}\t{ver_str}\t{title_str}{err_part}{warn_part}")
        if getattr(args, "completeness", False) or getattr(args, "completitud", False):
            comp = catalog.completitud(item["id"])
            missing_rec = f"\n  recomendadas que faltan: {', '.join(comp['faltan_recomendadas'])}" if comp["faltan_recomendadas"] else ""
            exts = f"\n  extensiones: {', '.join(comp['extensiones'])}" if comp["extensiones"] else ""
            pieces_str = ", ".join(comp["piezas"]) or "(solo n\u00facleo)"
            print(f"  piezas: {pieces_str}{missing_rec}{exts}")
        if require_impl:
            res = impl_map[item["id"]]
            print("  Implementado \u2713" if res["implementado"] else f"  NO IMPLEMENTADO ({len(res['errores'])}):"
                  + "".join(f"\n    - {x}" for x in res["errores"]))
            for warn in res["avisos"]:
                print(f"  aviso de calidad: {warn}")
        print(_road_to_publish(item, impl_map[item["id"]]))
    return 1 if unknown or failed else 0


def _gates_summary(manifest: dict, gate: dict) -> dict:
    """Per-publish-gate error counts for `validar --json` (structure, naming, implemented gate)."""
    counts = catalog.gate_counts(manifest["errores"])
    return {
        "estructura": {"errores": counts["estructura"], "bloquea": ["instalar", "publicar"]},
        "nomenclatura": {"errores": counts["nomenclatura"], "bloquea": ["publicar"]},
        "contenido": {"errores": 0 if gate.get("implementado") else len(gate.get("errores") or []), "bloquea": ["publicar"]},
    }


def _road_to_publish(manifest: dict, gate: dict) -> str:
    """One-line «camino a publicar» summary: pending count per gate plus the concrete next step."""
    counts = catalog.gate_counts(manifest["errores"])
    content = 0 if gate.get("implementado") else len(gate.get("errores") or [])
    pending = counts["estructura"] + counts["nomenclatura"] + content
    if not pending:
        return f"  camino a publicar: listo (publica con: uxyngraphar publicar {manifest['id']})"
    resumen = f"estructura {counts['estructura']}, nomenclatura {counts['nomenclatura']}, contenido {content}"
    siguiente = generator.pendientes(manifest["id"])["siguiente"]
    return f"  camino a publicar: {pending} pendientes ({resumen}) — siguiente: {siguiente}"


def cmd_groups(args) -> int:
    import groups

    grupos = groups

    if args.action and not args.args:
        raise ValueError(f"grupos {args.action}: falta el nombre del grupo")
    if args.action in ("save", "guardar"):
        print("\n".join(f"{args.args[0]}: {r}" for r in grupos.guardar(args.args[0], args.args[1:])))
        return 0
    if args.action in ("delete", "borrar"):
        grupos.borrar(args.args[0])
        print(f"grupo borrado: {args.args[0]}")
        return 0
    if args.action in ("matrix", "matriz"):
        matrix = grupos.matriz(args.args[0])
        if args.json:
            _print_json(matrix)
            return 0
        print("sistema\t" + "\t".join(r["nombre"] for r in matrix["repos"]))
        for sid in matrix["sistemas"]:
            cells = [r["sistemas"].get(sid) for r in matrix["repos"]]
            formatted = [
                "\u2014" if not c else c["version"] + ("" if c["integro"] else "!") + ("\u2191" if c["actualizable"] else "")
                for c in cells
            ]
            print(sid + "\t" + "\t".join(formatted))
        return 0
    if args.action in ("update", "verify", "apply-flow", "aplicar-flujo"):
        if args.action in ("apply-flow", "aplicar-flujo") and len(args.args) < 2:
            raise ValueError("grupos aplicar-flujo NOMBRE ID")
        rows = (
            grupos.actualizar(args.args[0]) if args.action == "update"
            else grupos.verificar(args.args[0]) if args.action == "verify"
            else grupos.aplicar_flujo(args.args[0], args.args[1])
        )
        if args.json:
            _print_json(rows)
        for row in rows if not args.json else []:
            if args.action == "update":
                detail = row.get("error") or (", ".join(row.get("actualizados", [])) or "al d\u00eda")
            else:
                contracts = f" \u00b7 contratos {row['contratos']}" if row.get("contratos") else ""
                detail = row.get("error") or (("con problemas" if row.get("codigo") else "bien") + contracts)
            print(f"{row.get('nombre') or Path(row['ruta']).name}: {detail}")
        return 1 if any(r.get("error") or r.get("codigo") for r in rows) else 0
    listing = grupos.listar()
    for name, paths in listing.items():
        print(f"{name}\t" + ", ".join(Path(p).name for p in paths))
    if not listing:
        print("No tienes grupos. Crea uno con \u00abuxyngraphar grupos guardar NOMBRE RUTA\u2026\u00bb.")
    return 0


def cmd_vocabulary(args) -> int:
    import vocabulary

    vocabulario = vocabulary
    root = Path(args.repo).resolve()
    if not (getattr(args, "apply", False) or getattr(args, "aplicar", False)):
        changes = vocabulario.plan(root)
        for change in changes:
            moved = f" \u2192 {change['destino']}" if change["destino"] != change["origen"] else ""
            print(f"{change['sistema']}: {change['ficha']} \u00ab{change['antes']}\u00bb \u2192 \u00ab{change['despues']}\u00bb{moved}")
        suffix = "\n(simulaci\u00f3n: a\u00f1ade --apply)" if changes else " (todo est\u00e1 en el vocabulario nuevo)"
        print(f"{len(changes)} fichas por migrar{suffix}")
        return 0
    res = vocabulario.aplicar(root)
    bk = res.get("respaldo") or res.get("backup") or ""
    backup_note = f"; respaldo en {bk}" if bk else ""
    print(f"{len(res['cambios'])} fichas migradas{backup_note}")
    return 0


# 1.x compatibility aliases
_lista, CON_REPO, _repo_inexistente = _parse_csv, REPO_REQUIRED_COMMANDS, _missing_repo_error
cmd_flujo, cmd_estado, cmd_verificar, cmd_andamiar = cmd_flow, cmd_status, cmd_verify, cmd_scaffold
_responde_si, _json, _imprimir_pendientes = _confirm_yes, _print_json, _print_pending
cmd_generar, _implementado, cmd_validar = cmd_generate, _check_implemented, cmd_validate
cmd_grupos, cmd_vocabulario = cmd_groups, cmd_vocabulary
