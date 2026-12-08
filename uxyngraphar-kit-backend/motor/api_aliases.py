"""Canonical English panel API routes mapped to/from Spanish 1.x aliases."""

from __future__ import annotations

# Canonical EN path -> Spanish 1.x alias path (handlers register on EN).
EN_TO_ES: dict[str, str] = {
    # Panel core routes (panel.py)
    "/api/redeem": "/api/canjear",
    "/api/session": "/api/sesion",
    "/api/code": "/api/codigo",
    "/api/heartbeat": "/api/latido",
    "/api/close": "/api/cerrar",
    "/api/restart": "/api/reiniciar",
    # Account & library
    "/api/account": "/api/cuenta",
    "/api/account/login": "/api/cuenta/iniciar",
    "/api/account/lookup": "/api/cuenta/consultar",
    "/api/account/logout": "/api/cuenta/cerrar",
    "/api/library": "/api/biblioteca",
    "/api/library/sync": "/api/biblioteca/sincronizar",
    # Remote systems
    "/api/systems/search": "/api/sistemas/buscar",
    "/api/systems/fetch": "/api/sistemas/traer",
    # Catalog & editor
    "/api/catalog": "/api/catalogo",
    "/api/catalog/files": "/api/catalogo/archivos",
    "/api/catalog/clock": "/api/catalogo/reloj",
    "/api/catalog/file": "/api/catalogo/archivo",
    "/api/catalog/file/delete": "/api/catalogo/archivo/borrar",
    "/api/catalog/file/rename": "/api/catalogo/archivo/renombrar",
    "/api/catalog/completeness": "/api/catalogo/completitud",
    "/api/catalog/pending": "/api/catalogo/pendientes",
    "/api/catalog/template-spec": "/api/catalogo/plantilla-spec",
    "/api/catalog/create": "/api/catalogo/crear",
    "/api/catalog/import": "/api/catalogo/importar",
    "/api/catalog/generate": "/api/catalogo/generar",
    "/api/catalog/piece": "/api/catalogo/pieza",
    "/api/catalog/version": "/api/catalogo/version",
    "/api/catalog/install-into": "/api/catalogo/instalar-en",
    "/api/catalog/publish": "/api/catalogo/publicar",
    # Annotations
    "/api/annotations": "/api/anotaciones",
    "/api/annotations/create": "/api/anotaciones/crear",
    "/api/annotations/update": "/api/anotaciones/cambiar",
    "/api/annotations/delete": "/api/anotaciones/borrar",
    # Creator & AI
    "/api/creator/draft": "/api/creador/borrador",
    "/api/creator/drafts": "/api/creador/borradores",
    "/api/creator/models": "/api/creador/modelos",
    "/api/creator/pull": "/api/creador/bajar",
    "/api/creator/push": "/api/creador/subir",
    "/api/creator/improve": "/api/creador/mejorar",
    "/api/creator/improve-snippet": "/api/creador/mejorar-fragmento",
    "/api/creator/review": "/api/creador/revisar",
    "/api/creator/chat": "/api/creador/chat",
    "/api/ai/subscriptions": "/api/ia/suscripciones",
    "/api/ai/subscriptions/status": "/api/ia/suscripciones/estado",
    "/api/ai/subscriptions/start": "/api/ia/suscripciones/iniciar",
    "/api/ai/subscriptions/cancel": "/api/ia/suscripciones/cancelar",
    # Agent (retired)
    "/api/agent/info": "/api/agente/info",
    "/api/agent/proposals": "/api/agente/propuestas",
    "/api/agent/progress": "/api/agente/progreso",
    "/api/agent/conversations": "/api/agente/conversaciones",
    "/api/agent/conversation": "/api/agente/conversacion",
    "/api/agent/turn": "/api/agente/turno",
    "/api/agent/decide": "/api/agente/decidir",
    "/api/agent/fix": "/api/agente/corregir",
    # GitHub & connections & MCP
    "/api/github/save": "/api/github/guardar",
    "/api/github/remove": "/api/github/quitar",
    "/api/github/test": "/api/github/probar",
    "/api/github/backup": "/api/github/respaldar",
    "/api/connections": "/api/conexiones",
    "/api/connections/connect": "/api/conexiones/conectar",
    "/api/connections/disconnect": "/api/conexiones/desconectar",
    "/api/connect": "/api/conectar",
    # Reports
    "/api/reports/preview": "/api/reportes/vista-previa",
    "/api/reports/send": "/api/reportes/enviar",
    # Repo
    "/api/repo/status": "/api/repo/estado",
    "/api/repo/flow": "/api/repo/flujo",
    "/api/repo/flow/presets": "/api/repo/flujo/presets",
    "/api/repo/flow/presets/save": "/api/repo/flujo/presets/guardar",
    "/api/repo/flow/presets/activate": "/api/repo/flujo/presets/activar",
    "/api/repo/flow/presets/delete": "/api/repo/flujo/presets/borrar",
    "/api/repo/backups": "/api/repo/respaldos",
    "/api/repo/integration": "/api/repo/integracion",
    "/api/repo/memories": "/api/repo/memorias",
    "/api/repo/memories/new": "/api/repo/memorias/nueva",
    "/api/repo/memories/approve": "/api/repo/memorias/aprobar",
    "/api/repo/memories/archive": "/api/repo/memorias/archivar",
    "/api/repo/install": "/api/repo/instalar",
    "/api/repo/update": "/api/repo/actualizar",
    "/api/repo/remove": "/api/repo/quitar",
    "/api/repo/uninstall": "/api/repo/desinstalar",
    "/api/repo/detach": "/api/repo/desinstalar",
    "/api/repo/verify": "/api/repo/verificar",
    "/api/repo/naming": "/api/repo/nomenclatura",
    "/api/repo/undo": "/api/repo/deshacer",
    "/api/repo/system/files": "/api/repo/sistema/archivos",
    "/api/repo/system/file": "/api/repo/sistema/archivo",
    "/api/repo/system/clock": "/api/repo/sistema/reloj",
    # Projects & organization
    "/api/projects": "/api/proyectos",
    "/api/projects/folders": "/api/proyectos/carpetas",
    "/api/projects/scan": "/api/proyectos/buscar",
    "/api/projects/add": "/api/proyectos/agregar",
    "/api/projects/remove": "/api/proyectos/quitar",
    "/api/projects/remove-plan": "/api/proyectos/plan-quitar",
    "/api/organization": "/api/organizacion",
    "/api/organization/folder": "/api/organizacion/carpeta",
    "/api/organization/folders/reorder": "/api/organizacion/carpetas/ordenar",
    "/api/organization/move": "/api/organizacion/mover",
    "/api/organization/tag": "/api/organizacion/etiqueta",
    "/api/organization/label": "/api/organizacion/etiquetar",
    "/api/organization/tags": "/api/organizacion/etiquetas",
    # My systems
    "/api/my-systems": "/api/mis-sistemas",
    "/api/my-systems/trash": "/api/mis-sistemas/papelera",
    "/api/my-systems/archived": "/api/mis-sistemas/archivados",
    "/api/my-systems/notices": "/api/mis-sistemas/avisos",
    "/api/my-systems/folder": "/api/mis-sistemas/carpeta",
    "/api/my-systems/move": "/api/mis-sistemas/mover",
    "/api/my-systems/archive": "/api/mis-sistemas/archivar",
    "/api/my-systems/delete": "/api/mis-sistemas/eliminar",
    "/api/my-systems/restore": "/api/mis-sistemas/restaurar",
    "/api/my-systems/empty-trash": "/api/mis-sistemas/vaciar",
    "/api/my-systems/duplicate": "/api/mis-sistemas/duplicar",
    "/api/my-systems/rename": "/api/mis-sistemas/renombrar",
    # Flows & groups
    "/api/flows": "/api/flujos",
    "/api/flows/export": "/api/flujos/exportar",
    "/api/flows/market": "/api/flujos/mercado",
    "/api/flows/save": "/api/flujos/guardar",
    "/api/flows/from-project": "/api/flujos/desde-proyecto",
    "/api/flows/fetch": "/api/flujos/traer",
    "/api/flows/apply": "/api/flujos/aplicar",
    "/api/flows/duplicate": "/api/flujos/duplicar",
    "/api/flows/delete": "/api/flujos/borrar",
    "/api/flows/import": "/api/flujos/importar",
    "/api/groups": "/api/grupos",
    "/api/groups/matrix": "/api/grupos/matriz",
    "/api/groups/save": "/api/grupos/guardar",
    "/api/groups/delete": "/api/grupos/borrar",
    "/api/groups/update": "/api/grupos/actualizar",
    "/api/groups/verify": "/api/grupos/verificar",
    "/api/groups/apply-flow": "/api/grupos/aplicar-flujo",
    # Tool, diagnostics, history, logs
    "/api/tool": "/api/herramienta",
    "/api/tool/latest": "/api/herramienta/ultima",
    "/api/tool/progress": "/api/herramienta/progreso",
    "/api/tool/update": "/api/herramienta/actualizar",
    "/api/tool/use": "/api/herramienta/usar",
    "/api/tool/projects": "/api/herramienta/proyectos",
    "/api/tool/previous": "/api/herramienta/anterior",
    "/api/tool/repair": "/api/herramienta/reparar",
    "/api/tool/uninstall": "/api/herramienta/desinstalar",
    "/api/tool/path": "/api/herramienta/path",
    "/api/shortcuts": "/api/accesos",
    "/api/welcome": "/api/bienvenida",
    "/api/notices": "/api/avisos",
    "/api/diagnostics": "/api/diagnostico",
    "/api/history": "/api/historial",
    "/api/logs": "/api/registros",
}

ES_TO_EN: dict[str, str] = {}
for _en, _es in EN_TO_ES.items():
    ES_TO_EN.setdefault(_es, _en)

# Map ES error codes & actions -> canonical EN (used by clients / tests).
ERROR_CODE_EN: dict[str, str] = {
    "campo_obligatorio": "required_field",
    "proyecto_no_registrado": "project_not_registered",
    "falta_confirmacion": "confirmation_required",
    "proyecto_ocupado": "project_busy",
    "de_pago": "paid_feature",
    "no_encontrado": "not_found",
    "ya_existe": "already_exists",
    "pedido_invalido": "invalid_request",
    "sin_sesion_cuenta": "account_session_required",
    "sin_permiso": "forbidden",
    "ajustes_claude_invalidos": "invalid_claude_settings",
    "codigo_caducado": "code_expired",
    "sin_sesion": "no_session",
    "ruta_desconocida": "unknown_route",
    "error_interno": "internal_error",
    "host_no_permitido": "host_not_allowed",
    "origen_no_permitido": "origin_not_allowed",
    "content_length_invalido": "invalid_content_length",
    "json_invalido": "invalid_json",
    "metodo_no_permitido": "method_not_allowed",
    "tiempo_agotado": "request_timeout",
    "pedido_demasiado_grande": "payload_too_large",
    "ruta_demasiado_larga": "uri_too_long",
    "cabeceras_demasiado_grandes": "headers_too_large",
    "version_http_no_admitida": "http_version_not_supported",
    "error_http": "http_error",
}

ERROR_ACTION_EN: dict[str, str] = {
    "registrar": "register",
    "confirmar": "confirm",
    "reintentar": "retry",
    "comprar": "purchase",
    "iniciar_sesion": "login",
    "corregir_ajustes": "fix_settings",
    "configurar_ia": "configure_ai",
    "abrir_de_nuevo": "reopen",
    "ver_registro": "view_log",
}


def resolve_handler_path(path: str) -> str:
    """Resolve an incoming EN or ES API path to the canonical English handler path."""
    clean = path.split("?", 1)[0]
    if clean in EN_TO_ES:
        return clean
    return ES_TO_EN.get(clean, clean)


def canonical_path(path: str) -> str:
    """Return canonical EN path for logging/documentation."""
    return resolve_handler_path(path)


def is_import_path(path: str) -> bool:
    return resolve_handler_path(path) == "/api/catalog/import"


def is_uninstall_path(path: str) -> bool:
    return resolve_handler_path(path) == "/api/tool/uninstall"
