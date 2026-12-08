"""CLI handlers for the always-on process core (linker + planner)."""

from __future__ import annotations

import json
import sys
from pathlib import Path


def _json(data) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def cmd_linker(args) -> int:
    import vinculador as linker

    root = Path(args.repo).resolve()
    action = args.accion_vinculador
    if action == "ruta":
        data = linker.route(root, args.acto)
        if args.json:
            _json(data)
        else:
            dest = data["destino"]
            print(f"acto\t{data['acto']}")
            print(f"destino\t{dest.get('type')}:{dest.get('id') or dest.get('label')}")
            print(f"motivo\t{data['motivo']}")
            if data.get("fallback_usado"):
                print("fallback\tsi")
        return 0
    if action == "mapa":
        if args.escribir:
            path = linker.write_map(root)
            data = linker.build_map(root)
            if args.json:
                _json({"ruta": str(path), **data})
            else:
                print(path)
            return 0
        data = linker.build_map(root)
        if args.json:
            _json(data)
        else:
            print(linker.render_map_markdown(data), end="")
        return 0
    print(f"error: acción desconocida: {action}", file=sys.stderr)
    return 2


def cmd_plan(args) -> int:
    import planificador as planner

    root = Path(args.repo).resolve()
    action = args.accion_plan
    if action == "nuevo":
        data = planner.create_plan(root, args.titulo, slug=args.slug or None)
        if args.json:
            _json(data)
        else:
            print(data["id"])
            print(data["ruta"])
        return 0
    if action == "aprobar":
        data = planner.approve_plan(root, args.id, human=bool(args.humano))
        if args.json:
            _json(data)
        else:
            print(f"{data['id']}\t{data['estado']}\tpaso={data['paso_actual']}")
        return 0
    if action == "listar":
        data = planner.list_plans(root)
        if args.json:
            _json(data)
        else:
            for item in data:
                print(f"{item['id']}\t{item['estado']}\t{item['paso_actual']}\t{item['titulo']}")
            if not data:
                print("(sin planes)")
        return 0
    if action == "estado":
        data = planner.plan_status(root, args.id)
        if args.json:
            _json(data)
        else:
            print(f"{data['id']}\t{data['estado']}\tpaso={data['paso_actual']}")
        return 0
    if action == "siguiente":
        data = planner.next_step(root, args.id)
        if args.json:
            _json(data)
        else:
            print(f"# {data['id']} · paso {data['paso_actual']}\n")
            print(data["paquete"])
            print(f"\n# {data['instruccion']}")
        return 0
    if action == "avanzar":
        data = planner.advance(root, args.id)
        if args.json:
            _json(data)
        else:
            print(f"{data['id']}\t{data['estado']}\tpaso={data['paso_actual']}")
        return 0
    if action == "bloquear":
        data = planner.block_plan(root, args.id, args.motivo or "")
        if args.json:
            _json(data)
        else:
            print(f"{data['id']}\tbloqueada\t{data['bloqueo']}")
        return 0
    if action == "derivar-lote":
        data = planner.derive_batch(root, args.id)
        if args.json:
            _json(data)
        else:
            print(f"{data['id']}\tpaso={data['paso_actual']}\tderivar_a={data.get('derivar_a') or '—'}")
            print(data["paquete"])
        return 0
    if action == "cerrar":
        data = planner.close_plan(root, args.id)
        if args.json:
            _json(data)
        else:
            print(f"{data['id']}\thecha")
        return 0
    if action == "indice":
        path = planner.refresh_index(root)
        if args.json:
            _json({"ruta": str(path), "planes": planner.list_plans(root)})
        else:
            print(path)
        return 0
    print(f"error: acción desconocida: {action}", file=sys.stderr)
    return 2


# 1.x aliases
cmd_vinculador, cmd_planificador = cmd_linker, cmd_plan
