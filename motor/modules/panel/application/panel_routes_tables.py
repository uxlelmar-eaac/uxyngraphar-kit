"""Panel API GET and POST route dispatch tables."""
from __future__ import annotations

from pathlib import Path

import api_aliases as _api_aliases
import catalogo as catalog
import flujos_guardados as saved_flows
import generador as generator
import herramienta as tool_mod
import proyectos as projects_mod
import publicacion as publishing
import remoto as remote
import repo
import transaccion as transaction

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
    import conexiones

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
    import especificacion as spec

    root = _repo_root(payload)
    system_id = _require_field(payload, "id", str)
    folder = root / spec.base.CARPETA_SISTEMAS_DE_GOBERNANZA / system_id
    if not folder.is_dir() or not spec.base.tiene_manifiesto(folder):
        raise FileNotFoundError(f"\u00ab{system_id}\u00bb no est\u00e1 instalado en {root}")
    return folder


def _installed_system_files(payload: dict) -> list[str]:
    import especificacion as spec

    return spec.base.archivos_del_sistema(_installed_system_dir(payload))


def _installed_system_open(payload: dict) -> dict:
    return catalog.abrir_en(_installed_system_dir(payload), _require_field(payload, "rel"))


def _installed_system_clock(payload: dict) -> dict:
    return catalog.reloj_en(_installed_system_dir(payload))


GET = {
    "/api/cuenta": _account_status,
    "/api/biblioteca": _library_status,
    "/api/sistemas/buscar": _server_search,
    "/api/catalogo": lambda _d: catalog.listar(),
    "/api/catalogo/archivos": lambda d: catalog.archivos(_require_field(d, "id")),
    "/api/catalogo/reloj": lambda d: catalog.reloj(_require_field(d, "id")),
    "/api/anotaciones": lambda d: __import__("anotaciones").listar(_require_field(d, "id", str)),
    "/api/catalogo/archivo": lambda d: catalog.abrir_archivo(_require_field(d, "id"), _require_field(d, "rel")),
    "/api/repo/sistema/archivos": _installed_system_files,
    "/api/repo/sistema/archivo": _installed_system_open,
    "/api/repo/sistema/reloj": _installed_system_clock,
    "/api/creador/borrador": lambda d: _web_draft(_require_field(d, "slug", str)),
    "/api/catalogo/completitud": lambda d: catalog.completitud(_require_field(d, "id")),
    "/api/catalogo/pendientes": lambda d: generator.pendientes(_require_field(d, "id")),
    "/api/catalogo/plantilla-spec": lambda d: generator.plantilla_spec(d.get("id") or "contratos-de-pago", d.get("familia") or "proceso"),
    "/api/creador/modelos": lambda _d: __import__("ia_local").modelos(),
    "/api/ia/suscripciones": lambda _d: __import__("ia_local").suscripciones(),
    "/api/ia/suscripciones/estado": lambda d: __import__("ia_local").estado_sesion_cli(_require_field(d, "id", str)),
    "/api/creador/borradores": lambda _d: __import__("creador").borradores(),
    "/api/agente/info": _uxyn_retired,
    "/api/github": lambda _d: __import__("respaldo_github").configuracion(),
    "/api/repo/git": lambda d: __import__("git_ignorar").estado(_repo_root(d)),
    "/api/conexiones": lambda _d: {"agentes": __import__("conexiones").resumen(projects_mod.listar()),
                                   "mcp_manual": __import__("conexiones").mcp_manual()},
    "/api/mcp": lambda _d: __import__("mcp_servidor").resumen_panel(projects_mod.listar()),
    "/api/conectar": _connect_view,
    "/api/agente/propuestas": _uxyn_retired,
    "/api/agente/progreso": _uxyn_retired,
    "/api/agente/conversaciones": _uxyn_retired,
    "/api/agente/conversacion": _uxyn_retired,
    "/api/repo/estado": _repo_status,
    "/api/repo/flujo": lambda d: _read_flow_readonly(_repo_root(d)),
    "/api/repo/flujo/presets": _project_presets,
    "/api/repo/respaldos": lambda d: transaction.listar(_repo_root(d)),
    "/api/repo/integracion": lambda d: __import__("integracion").estado(_repo_root(d)),
    "/api/repo/memorias": lambda d: __import__("memorias_repo").listar(_repo_root(d)),
    "/api/proyectos": lambda _d: projects_mod.resumenes(),
    "/api/proyectos/carpetas": lambda d: projects_mod.carpetas(d.get("ruta") or None),
    "/api/proyectos/buscar": lambda d: projects_mod.buscar(_require_field(d, "ruta")),
    "/api/flujos": lambda _d: saved_flows.listar(),
    "/api/flujos/exportar": lambda d: saved_flows.exportar(_require_field(d, "id")),
    "/api/flujos/mercado": lambda _d: _market_flows(),
    "/api/herramienta": lambda _d: tool_mod.info(),
    "/api/herramienta/ultima": lambda d: tool_mod.ultima(bool(d.get("forzar"))),
    "/api/herramienta/progreso": lambda _d: tool_mod.progreso(),
    "/api/accesos": lambda _d: tool_mod.accesos(),
    "/api/bienvenida": _welcome,
    "/api/avisos": lambda _d: __import__("diagnostico").avisos(),
    "/api/diagnostico": _diagnostics,
    "/api/grupos": lambda _d: __import__("grupos").listar(),
    "/api/organizacion": lambda _d: __import__("organizacion").leer(),
    "/api/mis-sistemas": lambda _d: __import__("mis_sistemas").vista(),
    "/api/mis-sistemas/papelera": lambda _d: __import__("mis_sistemas").papelera(),
    "/api/proyectos/plan-quitar": lambda d: __import__("quitar_proyecto").plan(_require_field(d, "ruta", str)),
    "/api/mis-sistemas/archivados": lambda _d: __import__("mis_sistemas").archivados(),
    "/api/mis-sistemas/avisos": lambda d: __import__("mis_sistemas").avisos_eliminar(_require_field(d, "id", str)),
    "/api/grupos/matriz": lambda d: __import__("grupos").matriz(_require_field(d, "nombre", str)),
    "/api/historial": lambda d: __import__("auditoria").leer(_parse_int(d, "limite", 100)),
    "/api/registros": lambda d: __import__("registros_panel").listar(_parse_int(d, "desde", 0)),
}

POST = {
    "/api/cuenta/iniciar": lambda d: remote.pedir_codigo(str(d.get("equipo") or "") or None),
    "/api/cuenta/consultar": _account_poll,
    "/api/cuenta/cerrar": lambda _d: remote.cerrar_sesion(),
    "/api/biblioteca/sincronizar": _library_sync,
    "/api/creador/bajar": lambda d: _creator_sync("bajar", d),
    "/api/creador/subir": lambda d: _creator_sync("subir", d),
    "/api/creador/mejorar": _creator_improve,
    "/api/creador/mejorar-fragmento": _improve_fragment,
    "/api/anotaciones/crear": lambda d: __import__("anotaciones").crear(
        _require_field(d, "id", str), _require_field(d, "archivo", str), _require_field(d, "tipo", str),
        _require_field(d, "cita", str), _require_field(d, "inicio", int), _require_field(d, "fin", int),
        str(d.get("nota") or ""),
    ),
    "/api/anotaciones/cambiar": lambda d: __import__("anotaciones").cambiar(
        _require_field(d, "id", str), _require_field(d, "anotacion", str),
        estado=d.get("estado") if isinstance(d.get("estado"), str) else None,
        nota=d.get("nota") if isinstance(d.get("nota"), str) else None,
    ),
    "/api/anotaciones/borrar": lambda d: __import__("anotaciones").borrar(_require_field(d, "id", str), _require_field(d, "anotacion", str)),
    "/api/creador/revisar": _creator_review,
    "/api/creador/chat": _creator_chat,
    "/api/agente/turno": _agent_turn,
    "/api/github/guardar": lambda d: __import__("respaldo_github").guardar(
        str(d.get("destino") or "general"), _require_field(d, "repo", str), str(d.get("token") or "") or None,
        str(d.get("frecuencia") or "cambio"), str(d.get("rama") or ""),
    ),
    "/api/github/quitar": lambda d: __import__("respaldo_github").quitar(str(d.get("destino") or "general")),
    "/api/github/probar": lambda d: __import__("respaldo_github").probar(
        str(d.get("destino") or "general"), str(d.get("repo") or "") or None, str(d.get("token") or "") or None,
    ),
    "/api/github/respaldar": lambda d: __import__("respaldo_github").respaldar(str(d.get("destino") or "general"), "manual"),
    "/api/repo/git": lambda d: __import__("git_ignorar").cambiar(_writable_root(d), bool(_require_field(d, "ignorar", bool)), bool(d.get("dejar_de_seguir"))),
    "/api/conexiones/conectar": lambda d: __import__("conexiones").conectar(_require_field(d, "agente", str), list(_require_field(d, "proyectos", list))),
    "/api/conexiones/desconectar": lambda d: __import__("conexiones").desconectar(_require_field(d, "agente", str), list(_require_field(d, "proyectos", list))),
    "/api/ia/suscripciones/iniciar": lambda d: __import__("ia_local").iniciar_sesion_cli(
        _require_field(d, "proveedor", str), abrir_navegador=d.get("abrir_navegador", True) is not False,
    ),
    "/api/ia/suscripciones/cancelar": lambda d: __import__("ia_local").cancelar_sesion_cli(_require_field(d, "id", str)),
    "/api/agente/decidir": _agent_decide,
    "/api/agente/corregir": _uxyn_retired,
    "/api/reportes/vista-previa": lambda d: _report_action(d, send=False),
    "/api/reportes/enviar": lambda d: _report_action(d, send=True),
    "/api/sistemas/traer": lambda d: {"ruta": str(remote.traer(_require_field(d, "ref", str)))},
    "/api/catalogo/crear": lambda d: str(catalog.crear(
        _require_field(d, "id"), _require_field(d, "titulo"), d.get("descripcion", ""),
        familia=d.get("familia", "proceso"), piezas=d.get("piezas"),
    )),
    "/api/catalogo/importar": _import_system,
    "/api/catalogo/generar": lambda d: generator.desde_spec(_require_field(d, "spec"), aplicar=bool(d.get("aplicar"))),
    "/api/catalogo/pieza": lambda d: (catalog.agregar_pieza if _require_field(d, "accion") == "agregar" else catalog.quitar_pieza)(
        _require_field(d, "id"), _require_field(d, "pieza"),
    ),
    "/api/catalogo/archivo": lambda d: {"errores": catalog.guardar_archivo(_require_field(d, "id"), _require_field(d, "rel"), _require_field(d, "contenido"))},
    "/api/catalogo/archivo/borrar": _delete_from_system,
    "/api/catalogo/archivo/renombrar": lambda d: {
        "rutas": catalog.renombrar_archivo(_require_field(d, "id", str), _require_field(d, "de", str), _require_field(d, "a", str)),
        "errores": __import__("especificacion").validar_sistema(catalog.carpeta(d["id"])),
    },
    "/api/catalogo/version": lambda d: catalog.versionar(_require_field(d, "id"), _require_field(d, "nivel"), nota=str(d.get("nota") or "")),
    "/api/catalogo/instalar-en": lambda d: [_install_into(r, list(_require_field(d, "ids", list))) for r in _require_field(d, "repos", list)],
    "/api/catalogo/publicar": lambda d: publishing.publicar_local(
        _require_field(d, "id", str), simular=bool(d.get("simular")), alinear_editor=bool(d.get("alinear_editor")),
    ),
    "/api/repo/instalar": lambda d: repo.instalar(_writable_root(d), list(_require_field(d, "ids", list)), sistema_base=d.get("base") or None),
    "/api/repo/actualizar": lambda d: repo.actualizar(_writable_root(d), list(d.get("ids") or []) or None, forzar=bool(d.get("forzar"))),
    "/api/repo/quitar": lambda d: repo.quitar(_writable_root(d, "quitar con su trabajo", bool(d.get("con_trabajo"))), _require_field(d, "id", str), bool(d.get("con_trabajo"))),
    "/api/repo/desinstalar": lambda d: _detach_project(_writable_root(d, "retirar con el trabajo", bool(d.get("con_trabajo"))), bool(d.get("con_trabajo"))),
    "/api/repo/verificar": lambda d: repo.verificar(_writable_root(d)),
    "/api/repo/flujo": _save_flow,
    "/api/repo/flujo/presets/guardar": _save_project_preset,
    "/api/repo/flujo/presets/activar": _activate_project_preset,
    "/api/repo/flujo/presets/borrar": _delete_project_preset,
    "/api/repo/nomenclatura": lambda d: __import__("vocabulario").aplicar(_writable_root(d, "migrar el vocabulario", destructive=True)),
    "/api/repo/integracion": _integration_action,
    "/api/repo/memorias/nueva": lambda d: {"id": __import__("memorias_repo").crear(
        _writable_root(d), _require_field(d, "sistema", str), _require_field(d, "slug", str),
        _require_field(d, "titulo", str), str(d.get("texto") or ""), str(d.get("motivo") or ""),
        str(d.get("fuente") or ""), d.get("valida_hasta") or None,
    )},
    "/api/repo/memorias/aprobar": lambda d: {"id": __import__("memorias_repo").aprobar(_writable_root(d), _require_field(d, "sistema", str), _require_field(d, "id", str))},
    "/api/repo/memorias/archivar": lambda d: {"id": __import__("memorias_repo").archivar(_writable_root(d), _require_field(d, "sistema", str), _require_field(d, "id", str))},
    "/api/grupos/guardar": lambda d: __import__("grupos").guardar(_require_field(d, "nombre", str), _require_field(d, "rutas", list)),
    "/api/grupos/borrar": lambda d: __import__("grupos").borrar(_require_field(d, "nombre", str)),
    "/api/grupos/actualizar": lambda d: __import__("grupos").actualizar(_require_field(d, "nombre", str)),
    "/api/grupos/verificar": lambda d: __import__("grupos").verificar(_require_field(d, "nombre", str)),
    "/api/grupos/aplicar-flujo": lambda d: __import__("grupos").aplicar_flujo(_require_field(d, "nombre", str), _require_field(d, "id", str)),
    "/api/repo/deshacer": lambda d: transaction.deshacer(_writable_root(d, "deshacer", destructive=True), d.get("respaldo") or None),
    "/api/proyectos/agregar": _add_projects,
    "/api/proyectos/quitar": lambda d: _remove_project(_require_field(d, "ruta"), d),
    "/api/organizacion/carpeta": _project_folder,
    "/api/organizacion/carpetas/ordenar": lambda d: __import__("organizacion").ordenar_carpetas(list(_require_field(d, "ids", list))),
    "/api/organizacion/mover": lambda d: __import__("organizacion").mover(list(_require_field(d, "rutas", list)), d.get("carpeta") or None, d.get("antes") or None),
    "/api/organizacion/etiqueta": _tag_action,
    "/api/organizacion/etiquetar": lambda d: __import__("organizacion").etiquetar(list(_require_field(d, "rutas", list)), _require_field(d, "etiqueta", str), d.get("poner", True) is not False),
    "/api/organizacion/etiquetas": lambda d: __import__("organizacion").poner_etiquetas(_require_field(d, "ruta", str), list(_require_field(d, "etiquetas", list))),
    "/api/mis-sistemas/carpeta": _system_folder,
    "/api/mis-sistemas/mover": lambda d: __import__("mis_sistemas").mover(list(_require_field(d, "ids", list)), d.get("carpeta") or None, d.get("antes") or None),
    "/api/mis-sistemas/archivar": lambda d: {"archivados": __import__("mis_sistemas").archivar(list(_require_field(d, "ids", list)), d.get("archivar", True) is not False)},
    "/api/mis-sistemas/eliminar": lambda d: __import__("mis_sistemas").eliminar(list(_require_field(d, "ids", list))),
    "/api/mis-sistemas/restaurar": lambda d: __import__("mis_sistemas").restaurar(_require_field(d, "entrada", str)),
    "/api/mis-sistemas/vaciar": lambda d: {"borradas": _empty_trash(d)},
    "/api/mis-sistemas/duplicar": lambda d: __import__("mis_sistemas").duplicar(_require_field(d, "id", str), _require_field(d, "nuevo_id", str), _require_field(d, "titulo", str)),
    "/api/mis-sistemas/renombrar": lambda d: __import__("mis_sistemas").renombrar(_require_field(d, "id", str), _require_field(d, "titulo", str), d.get("nuevo_id") or None),
    "/api/flujos/guardar": lambda d: saved_flows.guardar(_require_field(d, "flujo")),
    "/api/flujos/desde-proyecto": lambda d: saved_flows.desde_proyecto(_repo_root(d), _require_field(d, "nombre", str), d.get("descripcion", "")),
    "/api/flujos/traer": lambda d: {"id": saved_flows.traer(_require_field(d, "ref", str))},
    "/api/flujos/aplicar": lambda d: saved_flows.aplicar(_require_field(d, "id", str), _registered_paths(_require_field(d, "repos", list))),
    "/api/flujos/duplicar": lambda d: saved_flows.duplicar(_require_field(d, "id")),
    "/api/flujos/borrar": lambda d: saved_flows.borrar(_require_field(d, "id")),
    "/api/flujos/importar": lambda d: saved_flows.importar(_require_field(d, "datos")),
    "/api/herramienta/actualizar": lambda d: tool_mod.actualizar(str(d.get("version") or "")),
    "/api/herramienta/usar": lambda d: tool_mod.usar(_require_field(d, "version")),
    "/api/herramienta/proyectos": lambda _d: tool_mod.actualizar_proyectos(),
    "/api/herramienta/anterior": lambda _d: tool_mod.volver_anterior(),
    "/api/herramienta/reparar": lambda d: tool_mod.reparar(bool(d.get("proyectos"))),
    "/api/herramienta/desinstalar": lambda d: tool_mod.desinstalar(
        str(d.get("alcance") or "herramienta"), list(d.get("rutas") or []),
        bool(d.get("con_trabajo")), bool(d.get("simular")), bool(d.get("con_catalogo")),
    ),
    "/api/herramienta/path": lambda _d: tool_mod.agregar_path(),
    "/api/accesos": lambda d: tool_mod.cambiar_accesos(list(d.get("tipos") or [])),
}

for _en_path, _es_path in _api_aliases.EN_TO_ES.items():
    if _es_path in GET:
        GET.setdefault(_en_path, GET[_es_path])
    if _es_path in POST:
        POST.setdefault(_en_path, POST[_es_path])

# 1.x compatibility aliases
_conectar = _connect_view
_carpeta_sistema_instalado = _installed_system_dir
_sistema_instalado_archivos = _installed_system_files
_sistema_instalado_abrir = _installed_system_open
_sistema_instalado_reloj = _installed_system_clock
