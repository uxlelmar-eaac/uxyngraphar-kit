"""Creator CLI command handler."""
from __future__ import annotations

import json
import sys
from pathlib import Path


def _print_json(data) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def cmd_creator(args) -> int:
    import creator as creador

    action = args.action
    try:
        if action == "drafts":
            rows = creador.borradores()
            if args.json:
                _print_json(rows)
            for row in [] if args.json else rows:
                where = "en este equipo" if row.get("en_equipo") else "solo en la web"
                local_rev, web_rev = row.get("revision_equipo"), row.get("revision")
                if row.get("en_equipo") and isinstance(local_rev, int) and isinstance(web_rev, int) and web_rev > local_rev:
                    where += (
                        f", con la revisi\u00f3n {local_rev}: la web tiene cambios "
                        f"(uxyngraphar creador bajar {row.get('slug')})"
                    )
                print(f"{row.get('slug')}\trevisi\u00f3n {row.get('revision')}\t{row.get('titulo', '')}\t({where})")
            if not rows and not args.json:
                print("No tienes borradores en el Creador web.")
            return 0
        if action in ("pull", "push"):
            keep = getattr(args, "keep", None) or getattr(args, "conservar", None)
            res = (creador.bajar if action == "pull" else creador.subir)(args.slug, keep)
            if args.json:
                _print_json(res)
            else:
                print({
                    "al_dia": f"{args.slug}: ya estaba al d\u00eda (revisi\u00f3n {res['revision']})",
                    "conservado_local": (
                        f"{args.slug}: se conserva tu versi\u00f3n local; "
                        f"\u00abcreador subir {args.slug}\u00bb la lleva a la web"
                    ),
                    "subido": f"{args.slug}: subido a la web (revisi\u00f3n {res['revision']})",
                }.get(res["accion"], f"{args.slug}: en el cat\u00e1logo local ({res.get('ruta')}), revisi\u00f3n {res['revision']}"))
            return 0
        if action == "models":
            import local_ai as ia_local

            models = ia_local.modelos()
            if args.json:
                _print_json(models)
            for model in [] if args.json else models:
                label = model["nombre"] + " (tu suscripci\u00f3n)" if model.get("suscripcion") else model["modelo"]
                print(f"{model['proveedor']}\t{label}")
            if not models and not args.json:
                print("Ning\u00fan modelo local responde (arranca Ollama o el servidor de LM Studio) "
                      "ni hay CLI de suscripci\u00f3n instalada (claude, codex, copilot, qwen).")
            if not args.json and any(m.get("suscripcion") for m in models):
                print("Avisos de t\u00e9rminos de cada suscripci\u00f3n: panel \u203a Conexiones (o \u00abia_local.SUSCRIPCIONES\u00bb).")
            return 0
    except creador.Conflicto as exc:
        if args.json:
            _print_json({"conflicto": True, "slug": exc.slug, "revision_web": exc.revision_web, "diferencias": exc.diferencias})
        else:
            print(f"conflicto: {exc}", file=sys.stderr)
            for diff in exc.diferencias:
                print(f"\n\u2014 {diff['ruta']} ({diff['cambio']})\n{diff['diff']}")
        return 3
    folder = Path(args.dir)
    if action == "validate":
        res = creador.validar(folder)
        _print_json(res)
        return 0 if res["valido"] else 1
    if action == "new":
        _print_json(creador.nuevo(folder, args.id, args.title, args.family, args.description))
        return 0
    if action == "from-spec":
        res = creador.desde_spec(folder, creador.json_de_entrada(sys.stdin.read()))
        _print_json(res)
        return 1 if res["errores"] else 0
    out = getattr(args, "out", None) or getattr(args, "dest", None)
    _print_json(creador.empaquetar(folder, Path(out)))
    return 0


# 1.x compatibility aliases
_json = _print_json
cmd_creador = cmd_creator
