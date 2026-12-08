"""Panel API GET and POST route dispatch tables."""
from __future__ import annotations

from pathlib import Path

import api_aliases as _api_aliases
import catalog
import saved_flows
import generator
import tool as tool_mod
import projects as projects_mod
import publishing
import remote
import repo
import transaction

from .panel_routes_account import (
    _account_poll,
    _account_status,
    _add_projects,
    _agent_decide,
    _agent_turn,
    _creator_chat,
    _creator_improve,
    _creator_review,
    _creator_sync,
    _diagnostics,
    _import_system,
    _improve_fragment,
    _install_into,
    _integration_action,
    _library_status,
    _library_sync,
    _market_flows,
    _registered_paths,
    _report_action,
    _uxyn_retired,
    _web_draft,
)
from .panel_routes_helpers import (
    _activate_project_preset,
    _delete_project_preset,
    _detach_project,
    _parse_int,
    _project_presets,
    _read_flow_readonly,
    _repo_root,
    _repo_status,
    _require_field,
    _save_flow,
    _save_project_preset,
    _server_search,
    _welcome,
    _writable_root,
)
from .panel_routes_remove import (
    _delete_from_system,
    _empty_trash,
    _project_folder,
    _remove_project,
    _system_folder,
    _tag_action,
)


def _connect_view(payload: dict) -> dict:
    """Connect section payload: agents, projects, and copy-paste setup prompt."""
    import connections as conexiones

    listing = projects_mod.listar()
    agent = str(payload.get("agente") or "cursor")
    project = str(payload.get("proyecto") or (listing[0] if listing else ""))
    text = None
    if project or agent:
        try:
            text = conexiones.texto_conectar(agent, project or "<ruta-del-proyecto>")
        except ValueError as exc:
            text = {"error": str(exc), "prompt": "", "pasos": []}
    return {
        "agentes": conexiones.resumen(listing),
        "proyectos": [{"ruta": p, "nombre": Path(p).name} for p in listing],
        "texto": text,
    }


def _installed_system_dir(payload: dict) -> Path:
    """Return directory of an installed system inside a project (read-only view)."""
    import specification as spec

    root = _repo_root(payload)
    system_id = _require_field(payload, "id", str)
    folder = root / spec.base.CARPETA_SISTEMAS_DE_GOBERNANZA / system_id
    if not folder.is_dir() or not spec.base.tiene_manifiesto(folder):
        raise FileNotFoundError(f"\u00ab{system_id}\u00bb no est\u00e1 instalado en {root}")
    return folder


def _installed_system_files(payload: dict) -> list[str]:
    import specification as spec

    return spec.base.archivos_del_sistema(_installed_system_dir(payload))


def _installed_system_open(payload: dict) -> dict:
    return catalog.abrir_en(_installed_system_dir(payload), _require_field(payload, "rel"))


def _installed_system_clock(payload: dict) -> dict:
    return catalog.reloj_en(_installed_system_dir(payload))


GET = {
    "/api/account": _account_status,
    "/api/library": _library_status,
    "/api/systems/search": _server_search,
    "/api/catalog": lambda _d: catalog.listar(),
    "/api/catalog/files": lambda d: catalog.archivos(_require_field(d, "id")),
    "/api/catalog/clock": lambda d: catalog.reloj(_require_field(d, "id")),
    "/api/annotations": lambda d: __import__("anotaciones").listar(_require_field(d, "id", str)),
    "/api/catalog/file": lambda d: catalog.abrir_archivo(_require_field(d, "id"), _require_field(d, "rel")),
    "/api/repo/system/files": _installed_system_files,
    "/api/repo/system/file": _installed_system_open,
    "/api/repo/system/clock": _installed_system_clock,
    "/api/creator/draft": lambda d: _web_draft(_require_field(d, "slug", str)),
    "/api/catalog/completeness": lambda d: catalog.completitud(_require_field(d, "id")),
    "/api/catalog/pending": lambda d: generator.pendientes(_require_field(d, "id")),
    "/api/catalog/template-spec": lambda d: generator.plantilla_spec(d.get("id") or "contratos-de-pago", d.get("familia") or "proceso"),
    "/api/creator/models": lambda _d: __import__("local_ai").modelos(),
    "/api/ai/subscriptions": lambda _d: __import__("local_ai").suscripciones(),
    "/api/ai/subscriptions/status": lambda d: __import__("local_ai").estado_sesion_cli(_require_field(d, "id", str)),
    "/api/creator/drafts": lambda _d: __import__("creador").borradores(),
    "/api/agent/info": _uxyn_retired,
    "/api/github": lambda _d: __import__("respaldo_github").configuracion(),
    "/api/repo/git": lambda d: __import__("git_ignorar").estado(_repo_root(d)),
    "/api/connections": lambda _d: {"agentes": __import__("conexiones").resumen(projects_mod.listar()),
                                   "mcp_manual": __import__("conexiones").mcp_manual()},
    "/api/mcp": lambda _d: __import__("mcp_servidor").resumen_panel(projects_mod.listar()),
    "/api/connect": _connect_view,
    "/api/agent/proposals": _uxyn_retired,
    "/api/agent/progress": _uxyn_retired,
    "/api/agent/conversations": _uxyn_retired,
    "/api/agent/conversation": _uxyn_retired,
    "/api/repo/status": _repo_status,
    "/api/repo/flow": lambda d: _read_flow_readonly(_repo_root(d)),
    "/api/repo/flow/presets": _project_presets,
    "/api/repo/backups": lambda d: transaction.listar(_repo_root(d)),
    "/api/repo/integration": lambda d: __import__("integracion").estado(_repo_root(d)),
    "/api/repo/memories": lambda d: __import__("memorias_repo").listar(_repo_root(d)),
    "/api/projects": lambda _d: projects_mod.resumenes(),
    "/api/projects/folders": lambda d: projects_mod.carpetas(d.get("ruta") or None),
    "/api/projects/scan": lambda d: projects_mod.buscar(_require_field(d, "ruta")),
    "/api/flows": lambda _d: saved_flows.listar(),
    "/api/flows/export": lambda d: saved_flows.exportar(_require_field(d, "id")),
    "/api/flows/market": lambda _d: _market_flows(),
    "/api/tool": lambda _d: tool_mod.info(),
    "/api/tool/latest": lambda d: tool_mod.ultima(bool(d.get("forzar"))),
    "/api/tool/progress": lambda _d: tool_mod.progreso(),
    "/api/shortcuts": lambda _d: tool_mod.accesos(),
    "/api/welcome": _welcome,
    "/api/notices": lambda _d: __import__("diagnostico").avisos(),
    "/api/diagnostics": _diagnostics,
    "/api/groups": lambda _d: __import__("grupos").listar(),
    "/api/organization": lambda _d: __import__("organizacion").leer(),
    "/api/my-systems": lambda _d: __import__("mis_sistemas").vista(),
    "/api/my-systems/trash": lambda _d: __import__("mis_sistemas").papelera(),
    "/api/projects/remove-plan": lambda d: __import__("quitar_proyecto").plan(_require_field(d, "ruta", str)),
    "/api/my-systems/archived": lambda _d: __import__("mis_sistemas").archivados(),
    "/api/my-systems/notices": lambda d: __import__("mis_sistemas").avisos_eliminar(_require_field(d, "id", str)),
    "/api/groups/matrix": lambda d: __import__("grupos").matriz(_require_field(d, "nombre", str)),
    "/api/history": lambda d: __import__("auditoria").leer(_parse_int(d, "limite", 100)),
    "/api/logs": lambda d: __import__("registros_panel").listar(_parse_int(d, "desde", 0)),
}

POST = {
    "/api/account/login": lambda d: remote.pedir_codigo(str(d.get("equipo") or "") or None),
    "/api/account/lookup": _account_poll,
    "/api/account/logout": lambda _d: remote.cerrar_sesion(),
    "/api/library/sync": _library_sync,
    "/api/creator/pull": lambda d: _creator_sync("bajar", d),
    "/api/creator/push": lambda d: _creator_sync("subir", d),
    "/api/creator/improve": _creator_improve,
    "/api/creator/improve-snippet": _improve_fragment,
    "/api/annotations/create": lambda d: __import__("anotaciones").crear(
        _require_field(d, "id", str), _require_field(d, "archivo", str), _require_field(d, "tipo", str),
        _require_field(d, "cita", str), _require_field(d, "inicio", int), _require_field(d, "fin", int),
        str(d.get("nota") or ""),
    ),
    "/api/annotations/update": lambda d: __import__("anotaciones").cambiar(
        _require_field(d, "id", str), _require_field(d, "anotacion", str),
        estado=d.get("estado") if isinstance(d.get("estado"), str) else None,
        nota=d.get("nota") if isinstance(d.get("nota"), str) else None,
    ),
    "/api/annotations/delete": lambda d: __import__("anotaciones").borrar(_require_field(d, "id", str), _require_field(d, "anotacion", str)),
    "/api/creator/review": _creator_review,
    "/api/creator/chat": _creator_chat,
    "/api/agent/turn": _agent_turn,
    "/api/github/save": lambda d: __import__("respaldo_github").guardar(
        str(d.get("destino") or "general"), _require_field(d, "repo", str), str(d.get("token") or "") or None,
        str(d.get("frecuencia") or "cambio"), str(d.get("rama") or ""),
    ),
    "/api/github/remove": lambda d: __import__("respaldo_github").quitar(str(d.get("destino") or "general")),
    "/api/github/test": lambda d: __import__("respaldo_github").probar(
        str(d.get("destino") or "general"), str(d.get("repo") or "") or None, str(d.get("token") or "") or None,
    ),
    "/api/github/backup": lambda d: __import__("respaldo_github").respaldar(str(d.get("destino") or "general"), "manual"),
    "/api/repo/git": lambda d: __import__("git_ignorar").cambiar(_writable_root(d), bool(_require_field(d, "ignorar", bool)), bool(d.get("dejar_de_seguir"))),
    "/api/connections/connect": lambda d: __import__("conexiones").conectar(_require_field(d, "agente", str), list(_require_field(d, "proyectos", list))),
    "/api/connections/disconnect": lambda d: __import__("conexiones").desconectar(_require_field(d, "agente", str), list(_require_field(d, "proyectos", list))),
    "/api/ai/subscriptions/start": lambda d: __import__("local_ai").iniciar_sesion_cli(
        _require_field(d, "proveedor", str), abrir_navegador=d.get("abrir_navegador", True) is not False,
    ),
    "/api/ai/subscriptions/cancel": lambda d: __import__("local_ai").cancelar_sesion_cli(_require_field(d, "id", str)),
    "/api/agent/decide": _agent_decide,
    "/api/agent/fix": _uxyn_retired,
    "/api/reports/preview": lambda d: _report_action(d, send=False),
    "/api/reports/send": lambda d: _report_action(d, send=True),
    "/api/systems/fetch": lambda d: {"ruta": str(remote.traer(_require_field(d, "ref", str)))},
    "/api/catalog/create": lambda d: str(catalog.crear(
        _require_field(d, "id"), _require_field(d, "titulo"), d.get("descripcion", ""),
        familia=d.get("familia", "proceso"), piezas=d.get("piezas"),
    )),
    "/api/catalog/import": _import_system,
    "/api/catalog/generate": lambda d: generator.desde_spec(_require_field(d, "spec"), aplicar=bool(d.get("aplicar"))),
    "/api/catalog/piece": lambda d: (catalog.agregar_pieza if _require_field(d, "accion") == "agregar" else catalog.quitar_pieza)(
        _require_field(d, "id"), _require_field(d, "pieza"),
    ),
    "/api/catalog/file": lambda d: {"errores": catalog.guardar_archivo(_require_field(d, "id"), _require_field(d, "rel"), _require_field(d, "contenido"))},
    "/api/catalog/file/delete": _delete_from_system,
    "/api/catalog/file/rename": lambda d: {
        "rutas": catalog.renombrar_archivo(_require_field(d, "id", str), _require_field(d, "de", str), _require_field(d, "a", str)),
        "errores": __import__("especificacion").validar_sistema(catalog.carpeta(d["id"])),
    },
    "/api/catalog/version": lambda d: catalog.versionar(_require_field(d, "id"), _require_field(d, "nivel"), nota=str(d.get("nota") or "")),
    "/api/catalog/install-into": lambda d: [_install_into(r, list(_require_field(d, "ids", list))) for r in _require_field(d, "repos", list)],
    "/api/catalog/publish": lambda d: publishing.publicar_local(
        _require_field(d, "id", str), simular=bool(d.get("simular")), alinear_editor=bool(d.get("alinear_editor")),
    ),
    "/api/repo/install": lambda d: repo.instalar(_writable_root(d), list(_require_field(d, "ids", list)), sistema_base=d.get("base") or None),
    "/api/repo/update": lambda d: repo.actualizar(_writable_root(d), list(d.get("ids") or []) or None, forzar=bool(d.get("forzar"))),
    "/api/repo/remove": lambda d: repo.quitar(_writable_root(d, "quitar con su trabajo", bool(d.get("con_trabajo"))), _require_field(d, "id", str), bool(d.get("con_trabajo"))),
    "/api/repo/uninstall": lambda d: _detach_project(_writable_root(d, "retirar con el trabajo", bool(d.get("con_trabajo"))), bool(d.get("con_trabajo"))),
    "/api/repo/verify": lambda d: repo.verificar(_writable_root(d)),
    "/api/repo/flow": _save_flow,
    "/api/repo/flow/presets/save": _save_project_preset,
    "/api/repo/flow/presets/activate": _activate_project_preset,
    "/api/repo/flow/presets/delete": _delete_project_preset,
    "/api/repo/naming": lambda d: __import__("vocabulario").aplicar(_writable_root(d, "migrar el vocabulario", destructive=True)),
    "/api/repo/integration": _integration_action,
    "/api/repo/memories/new": lambda d: {"id": __import__("memorias_repo").crear(
        _writable_root(d), _require_field(d, "sistema", str), _require_field(d, "slug", str),
        _require_field(d, "titulo", str), str(d.get("texto") or ""), str(d.get("motivo") or ""),
        str(d.get("fuente") or ""), d.get("valida_hasta") or None,
    )},
    "/api/repo/memories/approve": lambda d: {"id": __import__("memorias_repo").aprobar(_writable_root(d), _require_field(d, "sistema", str), _require_field(d, "id", str))},
    "/api/repo/memories/archive": lambda d: {"id": __import__("memorias_repo").archivar(_writable_root(d), _require_field(d, "sistema", str), _require_field(d, "id", str))},
    "/api/groups/save": lambda d: __import__("grupos").guardar(_require_field(d, "nombre", str), _require_field(d, "rutas", list)),
    "/api/groups/delete": lambda d: __import__("grupos").borrar(_require_field(d, "nombre", str)),
    "/api/groups/update": lambda d: __import__("grupos").actualizar(_require_field(d, "nombre", str)),
    "/api/groups/verify": lambda d: __import__("grupos").verificar(_require_field(d, "nombre", str)),
    "/api/groups/apply-flow": lambda d: __import__("grupos").aplicar_flujo(_require_field(d, "nombre", str), _require_field(d, "id", str)),
    "/api/repo/undo": lambda d: transaction.deshacer(_writable_root(d, "deshacer", destructive=True), d.get("respaldo") or None),
    "/api/projects/add": _add_projects,
    "/api/projects/remove": lambda d: _remove_project(_require_field(d, "ruta"), d),
    "/api/organization/folder": _project_folder,
    "/api/organization/folders/reorder": lambda d: __import__("organizacion").ordenar_carpetas(list(_require_field(d, "ids", list))),
    "/api/organization/move": lambda d: __import__("organizacion").mover(list(_require_field(d, "rutas", list)), d.get("carpeta") or None, d.get("antes") or None),
    "/api/organization/tag": _tag_action,
    "/api/organization/label": lambda d: __import__("organizacion").etiquetar(list(_require_field(d, "rutas", list)), _require_field(d, "etiqueta", str), d.get("poner", True) is not False),
    "/api/organization/tags": lambda d: __import__("organizacion").poner_etiquetas(_require_field(d, "ruta", str), list(_require_field(d, "etiquetas", list))),
    "/api/my-systems/folder": _system_folder,
    "/api/my-systems/move": lambda d: __import__("mis_sistemas").mover(list(_require_field(d, "ids", list)), d.get("carpeta") or None, d.get("antes") or None),
    "/api/my-systems/archive": lambda d: {"archivados": __import__("mis_sistemas").archivar(list(_require_field(d, "ids", list)), d.get("archivar", True) is not False)},
    "/api/my-systems/delete": lambda d: __import__("mis_sistemas").eliminar(list(_require_field(d, "ids", list))),
    "/api/my-systems/restore": lambda d: __import__("mis_sistemas").restaurar(_require_field(d, "entrada", str)),
    "/api/my-systems/empty-trash": lambda d: {"borradas": _empty_trash(d)},
    "/api/my-systems/duplicate": lambda d: __import__("mis_sistemas").duplicar(_require_field(d, "id", str), _require_field(d, "nuevo_id", str), _require_field(d, "titulo", str)),
    "/api/my-systems/rename": lambda d: __import__("mis_sistemas").renombrar(_require_field(d, "id", str), _require_field(d, "titulo", str), d.get("nuevo_id") or None),
    "/api/flows/save": lambda d: saved_flows.guardar(_require_field(d, "flujo")),
    "/api/flows/from-project": lambda d: saved_flows.desde_proyecto(_repo_root(d), _require_field(d, "nombre", str), d.get("descripcion", "")),
    "/api/flows/fetch": lambda d: {"id": saved_flows.traer(_require_field(d, "ref", str))},
    "/api/flows/apply": lambda d: saved_flows.aplicar(_require_field(d, "id", str), _registered_paths(_require_field(d, "repos", list))),
    "/api/flows/duplicate": lambda d: saved_flows.duplicar(_require_field(d, "id")),
    "/api/flows/delete": lambda d: saved_flows.borrar(_require_field(d, "id")),
    "/api/flows/import": lambda d: saved_flows.importar(_require_field(d, "datos")),
    "/api/tool/update": lambda d: tool_mod.actualizar(str(d.get("version") or "")),
    "/api/tool/use": lambda d: tool_mod.usar(_require_field(d, "version")),
    "/api/tool/projects": lambda _d: tool_mod.actualizar_proyectos(),
    "/api/tool/previous": lambda _d: tool_mod.volver_anterior(),
    "/api/tool/repair": lambda d: tool_mod.reparar(bool(d.get("proyectos"))),
    "/api/tool/uninstall": lambda d: tool_mod.desinstalar(
        str(d.get("alcance") or "herramienta"), list(d.get("rutas") or []),
        bool(d.get("con_trabajo")), bool(d.get("simular")), bool(d.get("con_catalogo")),
    ),
    "/api/tool/path": lambda _d: tool_mod.agregar_path(),
    "/api/shortcuts": lambda d: tool_mod.cambiar_accesos(list(d.get("tipos") or [])),
}

for _en_path, _es_path in _api_aliases.EN_TO_ES.items():
    if _en_path in GET:
        GET.setdefault(_es_path, GET[_en_path])
    if _en_path in POST:
        POST.setdefault(_es_path, POST[_en_path])

# 1.x compatibility aliases
_conectar = _connect_view
_carpeta_sistema_instalado = _installed_system_dir
_sistema_instalado_archivos = _installed_system_files
_sistema_instalado_abrir = _installed_system_open
_sistema_instalado_reloj = _installed_system_clock
