"""Comando «creador» de la CLI."""
from __future__ import annotations

import json
import sys
from pathlib import Path


def _json(datos) -> None:
    print(json.dumps(datos, ensure_ascii=False, indent=2))


def cmd_creador(a) -> int:
    import creador
    try:
        if a.accion == "borradores":
            filas = creador.borradores()
            if a.json:
                _json(filas)
            for f in [] if a.json else filas:
                aqui = "en este equipo" if f.get("en_equipo") else "solo en la web"
                local, web = f.get("revision_equipo"), f.get("revision")
                if f.get("en_equipo") and isinstance(local, int) and isinstance(web, int) and web > local:
                    aqui += f", con la revisión {local}: la web tiene cambios (uxyngraphar creador bajar {f.get('slug')})"
                print(f"{f.get('slug')}\trevisión {f.get('revision')}\t{f.get('titulo', '')}\t({aqui})")
            if not filas and not a.json:
                print("No tienes borradores en el Creador web.")
            return 0
        if a.accion in ("bajar", "subir"):
            r = (creador.bajar if a.accion == "bajar" else creador.subir)(a.slug, a.conservar)
            if a.json:
                _json(r)
            else:
                print({"al_dia": f"{a.slug}: ya estaba al día (revisión {r['revision']})",
                       "conservado_local": f"{a.slug}: se conserva tu versión local; «creador subir {a.slug}» la lleva a la web",
                       "subido": f"{a.slug}: subido a la web (revisión {r['revision']})"}.get(
                    r["accion"], f"{a.slug}: en el catálogo local ({r.get('ruta')}), revisión {r['revision']}"))
            return 0
        if a.accion == "modelos":
            import ia_local
            modelos = ia_local.modelos()
            if a.json:
                _json(modelos)
            for m in [] if a.json else modelos:
                print(f"{m['proveedor']}\t{m['nombre'] + ' (tu suscripción)' if m.get('suscripcion') else m['modelo']}")
            if not modelos and not a.json:
                print("Ningún modelo local responde (arranca Ollama o el servidor de LM Studio) "
                      "ni hay CLI de suscripción instalada (claude, codex, copilot, qwen).")
            if not a.json and any(m.get("suscripcion") for m in modelos):
                print("Avisos de términos de cada suscripción: panel › Conexiones (o «ia_local.SUSCRIPCIONES»).")
            return 0
    except creador.Conflicto as e:
        if a.json:
            _json({"conflicto": True, "slug": e.slug, "revision_web": e.revision_web, "diferencias": e.diferencias})
        else:
            print(f"conflicto: {e}", file=sys.stderr)
            for d in e.diferencias:
                print(f"\n— {d['ruta']} ({d['cambio']})\n{d['diff']}")
        return 3
    carpeta = Path(a.dir)
    if a.accion == "validar":
        r = creador.validar(carpeta)
        _json(r)
        return 0 if r["valido"] else 1
    if a.accion == "nuevo":
        _json(creador.nuevo(carpeta, a.id, a.titulo, a.familia, a.descripcion))
        return 0
    if a.accion == "desde-spec":
        r = creador.desde_spec(carpeta, creador.json_de_entrada(sys.stdin.read()))
        _json(r)
        return 1 if r["errores"] else 0
    _json(creador.empaquetar(carpeta, Path(a.destino)))
    return 0