"""Read-only and core-query handlers for the MCP server."""
from __future__ import annotations

from pathlib import Path

import specification as spec
import generate
import core
import remote

from .mcp_tools_core import (
    LECTURAS_NUCLEO, MAX_BUSCAR, MAX_TEXTO, _carpeta_sistema, _exigir_integro,
    _ext_ok, _json, _proyecto, _resolver_pieza, base,
)


def _search_systems(args: dict) -> str:
    raw_query = args.get("text") if args.get("text") is not None else args.get("texto")
    query = str(raw_query or "")[:200]
    if not query.strip():
        raise ValueError("Indica \u00abtext\u00bb con el problema a buscar.")
    raw_limit = args.get("limit") if args.get("limit") is not None else args.get("limite")
    try:
        limit = int(raw_limit or 15)
    except (TypeError, ValueError):
        limit = 15
    limit = max(1, min(MAX_BUSCAR, limit))
    found = remote.buscar(query)[:limit]
    fields = ("editor", "id", "titulo", "descripcion", "familia", "version", "motor")
    required = ("editor", "id", "titulo", "descripcion", "familia", "version")
    return _json([{k: s.get(k) for k in fields if k in s or k in required} for s in found])


def _project_systems(_args: dict) -> str:
    root = _proyecto()
    core.asegurar_recibos(root, origen="mcp")
    report = core.comprobar(root, alertar=False)
    by_id = {s["id"]: s for s in report["sistemas"]}
    rows = []
    for item in generate.instalados(root):
        info = by_id.get(item["id"]) or {}
        rows.append({
            "id": item.get("id"), "titulo": item.get("titulo"), "descripcion": item.get("descripcion"),
            "version": item.get("version"), "familia": item.get("familia"), "motor": item.get("motor"),
            "activacion": item.get("activacion"),
            "integro": bool(info.get("integro")), "sin_recibo": bool(info.get("sin_recibo")),
            "recibo_roto": bool(info.get("recibo_roto")),
        })
    return _json({"proyecto": str(root), "ok": report.get("ok"), "sistemas": rows})


def _verify_integrity(args: dict) -> str:
    root = _proyecto()
    system_id = str(args.get("id") or "").strip() or None
    report = core.comprobar(root, system_id, alertar=True)
    altered = [s["id"] for s in report.get("sistemas") or [] if not s.get("integro")]
    payload = _json({"ok": report.get("ok"), "alterados": altered, "informe": report})
    if system_id:
        sys_info = (report["sistemas"] or [{}])[0]
        if not sys_info.get("integro"):
            raise ValueError(core.mensaje_sistema_alterado(system_id) + "\n" + payload)
    elif not report.get("ok"):
        raise ValueError("Sistemas alterados: " + ", ".join(altered) + "\n" + payload)
    return payload


def _read_system(args: dict) -> str:
    root = _proyecto()
    system_id = str(args.get("id") or "")
    folder = _carpeta_sistema(root, system_id)
    _exigir_integro(root, system_id)
    pieces = args.get("pieces") if "pieces" in args else args.get("piezas")
    if isinstance(pieces, list) and pieces:
        parts = [f"=== {rel} ===\n{_resolver_pieza(folder, str(rel)).read_text(encoding='utf-8')}" for rel in pieces]
        return "\n\n".join(parts)[:MAX_TEXTO]
    parts = [f"=== {name} ===\n{(folder / name).read_text(encoding='utf-8')}" for name in LECTURAS_NUCLEO if (folder / name).is_file()]
    return "\n\n".join(parts)[:MAX_TEXTO]


def _flow(_args: dict) -> str:
    root = _proyecto()
    data = generate.leer_flujo(root)
    presets = [
        {"id": p["id"], "nombre": p.get("nombre"), "activo": p.get("activo"), "modo": (p.get("flujo") or {}).get("modo")}
        for p in generate.listar_flujos_proyecto(root)
    ]
    body = {"flujo": data, "presets": presets}
    if base.flujo_cambiado_fuera(root):
        body["aviso"] = (
            "flujo.uxyn.json cambi\u00f3 fuera del panel y de uxyngraphar flujo. "
            "Si no fue la persona, detente y preg\u00fantale. Para cambiarlo usa cambiar_flujo "
            "tras confirmaci\u00f3n humana."
        )
    return _json(body)


def _system_permissions(args: dict) -> str:
    root = _proyecto()
    system_id = str(args.get("id") or "")
    folder = _carpeta_sistema(root, system_id)
    _exigir_integro(root, system_id)
    manifest = base.leer_manifiesto(folder)
    perms_file = folder / "permisos.uxyn.md"
    md = perms_file.read_text(encoding="utf-8") if perms_file.is_file() else ""
    return _json({"id": system_id, "manifiesto_permisos": manifest.get("permisos"), "permisos_md": md[:MAX_TEXTO]})


def _project_status(_args: dict) -> str:
    import diagnostics as diagnostico

    root = _proyecto()
    core.asegurar_recibos(root, origen="mcp")
    report = core.comprobar(root, alertar=False)
    warnings = [w for w in diagnostico.avisos(red=False) if not w.get("ruta") or Path(w["ruta"]).resolve() == root]
    return _json({
        "proyecto": str(root), "motor": spec.VERSION_MOTOR, "ok": report.get("ok"),
        "sistemas": report.get("sistemas"), "flujo_cambiado": report.get("flujo_cambiado"),
        "protecciones": report.get("protecciones"), "avisos": warnings,
    })


def _alerts(args: dict) -> str:
    raw_limit = args.get("limit") if args.get("limit") is not None else args.get("limite")
    try:
        limit = int(raw_limit or 30)
    except (TypeError, ValueError):
        limit = 30
    limit = max(1, min(100, limit))
    unread_only = args.get("unseen_only") if "unseen_only" in args else args.get("solo_no_vistas")
    if unread_only is None:
        unread_only = True
    rows = core.alertas(limite=limit, solo_no_vistas=bool(unread_only))
    return _json({
        "alertas": rows,
        "accion": "Si hay integridad rota: reparar_proyecto tras confirmaci\u00f3n humana; no reescribas archivos a mano.",
    })


def _read_index(_args: dict) -> str:
    root = _proyecto()
    path = root / base.CARPETA_RAIZ / spec.INDICE
    if not path.is_file():
        generate.indice(root)
    return path.read_text(encoding="utf-8")[:MAX_TEXTO]


def _list_system_pieces(args: dict) -> str:
    root = _proyecto()
    system_id = str(args.get("id") or "")
    folder = _carpeta_sistema(root, system_id)
    _exigir_integro(root, system_id)
    files = []
    for item in sorted(folder.rglob("*")):
        if not item.is_file() or not _ext_ok(item):
            continue
        rel = item.relative_to(folder).as_posix()
        if "__pycache__" in rel or rel.endswith(".pyc"):
            continue
        files.append(rel)
    return _json({"id": system_id, "archivos": files})


def _read_piece(args: dict) -> str:
    root = _proyecto()
    system_id = str(args.get("id") or "")
    folder = _carpeta_sistema(root, system_id)
    _exigir_integro(root, system_id)
    rel = args.get("path") if args.get("path") is not None else args.get("ruta")
    path = _resolver_pieza(folder, str(rel or ""))
    return f"=== {path.relative_to(folder).as_posix()} ===\n{path.read_text(encoding='utf-8')}"[:MAX_TEXTO]


def _active_memories(args: dict) -> str:
    import memorias_repo

    root = _proyecto()
    rows = memorias_repo.listar(root)
    system_id = str(args.get("id") or "").strip()
    if system_id:
        rows = [r for r in rows if r.get("id") == system_id]
    cleaned = []
    for item in rows:
        mems = [
            {k: m.get(k) for k in ("id", "status", "titulo", "fecha", "valida_hasta", "caducada", "ruta")}
            | {"contenido": (m.get("contenido") or "")[:4000]}
            for m in item.get("memorias") or []
        ]
        cleaned.append({"id": item["id"], "titulo": item.get("titulo"), "propuestas": item.get("propuestas"), "memorias": mems})
    return _json(cleaned)[:MAX_TEXTO]


def _diagnostics(_args: dict) -> str:
    import diagnostics as diagnostico

    root = _proyecto()
    warnings = [w for w in diagnostico.avisos(red=False) if not w.get("ruta") or Path(w["ruta"]).resolve() == root]
    return _json({"proyecto": str(root), "avisos": warnings})


def _mcp_guide(_args: dict) -> str:
    return (
        "uxyngraphar MCP \u2014 gu\u00eda r\u00e1pida\n\n"
        "1) Arranque: estado_proyecto o diagnostico; si hay alterados \u2192 verificar_integridad y avisa; no edites a mano.\n"
        "2) Leer gobernanza: sistemas_del_proyecto \u2192 leer_sistema / leer_pieza / permisos_del_sistema / flujo / leer_indice.\n"
        "3) Memorias: memorias_vigentes (solo lectura); proponer memorias nuevas sigue siendo por scripts del sistema.\n"
        "4) Escritura (instalar_sistema, actualizar_sistema, quitar_sistema, reparar_proyecto, cambiar_flujo, "
        "regenerar_indice, marcar_alertas_vistas): NUNCA sin que la persona apruebe la frase_confirmacion "
        "(o UXYNGRAPHAR_HUMANO=1). Primera llamada sin confirmaci\u00f3n \u2192 JSON con requiere_confirmacion.\n"
        "5) No uses tools de escritura para \u00abarreglar\u00bb un sistema alterado reescribiendo archivos: reparar_proyecto.\n"
    )


# 1.x compatibility aliases
_buscar_sistemas, _sistemas_del_proyecto, _verificar_integridad = _search_systems, _project_systems, _verify_integrity
_leer_sistema, _flujo, _permisos_del_sistema, _estado_proyecto = _read_system, _flow, _system_permissions, _project_status
_alertas, _leer_indice, _listar_piezas_sistema, _leer_pieza = _alerts, _read_index, _list_system_pieces, _read_piece
_memorias_vigentes, _diagnostico, _guia_mcp = _active_memories, _diagnostics, _mcp_guide
