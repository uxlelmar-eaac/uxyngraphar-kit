"""CLI handlers for the always-on process core."""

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
    if action == "clasificar":
        data = linker.classify_and_route(root, args.texto or "")
        if args.json:
            _json(data)
        else:
            c = data["clasificacion"]
            print(f"acto\t{c.get('acto') or '—'}")
            print(f"confianza\t{c.get('confianza')}")
            print(f"ambiguo\t{'si' if c.get('ambiguo') else 'no'}")
            print(f"requiere_clarificacion\t{'si' if data.get('requiere_clarificacion') else 'no'}")
            print(f"siguiente\t{data.get('siguiente')}")
            if data.get("ruta"):
                dest = data["ruta"]["destino"]
                print(f"destino\t{dest.get('type')}:{dest.get('id') or dest.get('label')}")
        return 0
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
            print(f"{data['id']}\tpaso={data['paso_actual']}\tins={data.get('ins_id') or '—'}")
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


def cmd_instruction(args) -> int:
    import instrucciones as instructions

    root = Path(args.repo).resolve()
    action = args.accion_instruccion
    if action == "nuevo":
        data = instructions.create_instruction(
            root, args.titulo, acto=args.acto or "editar", slug=args.slug or None,
            plan_id=getattr(args, "plan_id", "") or "",
        )
        if args.json:
            _json(data)
        else:
            print(data["id"])
            print(data["ruta"])
        return 0
    if action == "aprobar":
        data = instructions.approve(root, args.id, human=bool(args.humano))
        if args.json:
            _json(data)
        else:
            print(f"{data['id']}\t{data['estado']}")
        return 0
    if action == "cerrar":
        data = instructions.close(root, args.id)
        if args.json:
            _json(data)
        else:
            print(f"{data['id']}\thecha")
        return 0
    if action == "listar":
        data = instructions.list_instructions(root)
        if args.json:
            _json(data)
        else:
            for item in data:
                print(f"{item['id']}\t{item['estado']}\t{item['acto']}\t{item['titulo']}")
            if not data:
                print("(sin instrucciones)")
        return 0
    if action == "estado":
        data = instructions.status(root, args.id)
        if args.json:
            _json(data)
        else:
            print(f"{data['id']}\t{data['estado']}\tact={data['acto']}")
        return 0
    if action == "contexto":
        data = instructions.context_pack(root, args.id)
        if args.json:
            _json(data)
        else:
            print(f"# {data['id']}\n")
            print(data["contexto"])
            print(f"\n# {data['instruccion']}")
        return 0
    print(f"error: acción desconocida: {action}", file=sys.stderr)
    return 2


def cmd_question(args) -> int:
    import preguntas as clarify

    root = Path(args.repo).resolve()
    action = args.accion_pregunta
    if action == "abrir":
        data = clarify.open_question(
            root, args.titulo, question=args.pregunta or "", act_hint=args.acto or "",
        )
        if args.json:
            _json(data)
        else:
            print(data["id"])
            print(data["ruta"])
        return 0
    if action == "listar":
        data = clarify.list_questions(root, only_open=bool(getattr(args, "abiertas", False)))
        if args.json:
            _json(data)
        else:
            for item in data:
                print(f"{item['id']}\t{item['estado']}\t{item['titulo']}")
            if not data:
                print("(sin preguntas)")
        return 0
    if action == "resolver":
        data = clarify.resolve(root, args.id, human=bool(args.humano), answer=args.respuesta or "")
        if args.json:
            _json(data)
        else:
            print(f"{data['id']}\tresuelta")
        return 0
    if action == "descartar":
        data = clarify.discard(root, args.id, human=bool(args.humano))
        if args.json:
            _json(data)
        else:
            print(f"{data['id']}\tdescartada")
        return 0
    print(f"error: acción desconocida: {action}", file=sys.stderr)
    return 2


def cmd_session_state(args) -> int:
    import estado_sesion as session_state

    root = Path(args.repo).resolve()
    if args.escribir:
        path = session_state.refresh(root)
        if args.json:
            _json({"ruta": str(path), **session_state.snapshot(root)})
        else:
            print(path)
        return 0
    text = session_state.read_or_create(root)
    if args.json:
        _json(session_state.snapshot(root))
    else:
        print(text, end="" if text.endswith("\n") else "\n")
    return 0


def cmd_close_check(args) -> int:
    import verificar_cierre as close_check

    root = Path(args.repo).resolve()
    data = close_check.verify(root)
    if args.json:
        _json(data)
    else:
        print(f"cierre\t{data['summary']}")
        for issue in data.get("issues") or []:
            print(f"issue\t{issue}")
        for warn in data.get("warnings") or []:
            print(f"warning\t{warn}")
        print(f"estado\t{data['estado']}")
        print(f"pendientes\t{data['pendientes']}")
    return 0 if data.get("ok") else 1


def cmd_inbox(args) -> int:
    import pendientes as inbox

    root = Path(args.repo).resolve()
    if getattr(args, "escribir", False):
        path = inbox.refresh(root)
        data = inbox.list_pending(root)
        data["ruta"] = str(path)
    else:
        data = inbox.list_pending(root)
        inbox.refresh(root)
    if args.json:
        _json(data)
    else:
        print(f"total\t{data['total']}")
        for bucket, items in (data.get("buckets") or {}).items():
            for item in items:
                print(f"{bucket}\t{item['id']}\t{item['titulo']}")
        if data["total"] == 0:
            print("(sin pendientes)")
    return 0


def cmd_tool(args) -> int:
    import herramientas_autorizadas as tools

    root = Path(args.repo).resolve()
    action = args.accion_herramienta
    if action == "proponer":
        data = tools.propose(root, args.titulo, scope=args.alcance or "")
        if args.json:
            _json(data)
        else:
            print(data["id"])
            print(data["ruta"])
        return 0
    if action == "promover":
        data = tools.promote(root, args.id, human=bool(args.humano))
        if args.json:
            _json(data)
        else:
            print(f"{data['id']}\tvigente")
        return 0
    if action == "retirar":
        data = tools.retire(root, args.id, human=bool(args.humano))
        if args.json:
            _json(data)
        else:
            print(f"{data['id']}\tretirada")
        return 0
    if action == "listar":
        data = tools.list_tools(root)
        if args.json:
            _json(data)
        else:
            for item in data["vigentes"]:
                print(f"HER\t{item['id']}\t{item['titulo']}")
            for item in data["propuestas"]:
                print(f"PRO\t{item['id']}\t{item['titulo']}")
            if not data["vigentes"] and not data["propuestas"]:
                print("(sin herramientas)")
        return 0
    print(f"error: acción desconocida: {action}", file=sys.stderr)
    return 2


def cmd_area(args) -> int:
    import areas

    root = Path(args.repo).resolve()
    action = args.accion_area
    if action == "nuevo":
        data = areas.upsert(root, args.titulo, purpose=args.proposito or "", slug=args.slug or None)
        if args.json:
            _json(data)
        else:
            print(data["id"])
            print(data["ruta"])
        return 0
    if action == "listar":
        data = areas.list_areas(root)
        if args.json:
            _json(data)
        else:
            for item in data:
                print(f"{item['id']}\t{item['titulo']}")
            if not data:
                print("(sin áreas)")
        return 0
    if action == "indice":
        path = areas.refresh_index(root)
        if args.json:
            _json({"ruta": str(path), "areas": areas.list_areas(root)})
        else:
            print(path)
        return 0
    print(f"error: acción desconocida: {action}", file=sys.stderr)
    return 2


# 1.x aliases
cmd_vinculador, cmd_planificador = cmd_linker, cmd_plan
cmd_instruccion = cmd_instruction
cmd_pregunta = cmd_question
cmd_estado_sesion = cmd_session_state
cmd_verificar_cierre = cmd_close_check
cmd_pendientes = cmd_inbox
cmd_herramienta = cmd_tool
