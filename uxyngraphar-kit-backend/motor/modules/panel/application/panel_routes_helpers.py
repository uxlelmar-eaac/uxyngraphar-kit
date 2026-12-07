"""Panel API shared helpers, error classification, and repo/flow handlers."""
from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

import api_aliases as _api_aliases
import casa as home_mod
import generar as generate
import herramienta as tool_mod
import proyectos as projects_mod
import remoto as remote
import repo
import transaccion as transaction

USER_ERRORS = (
    ValueError, FileNotFoundError, FileExistsError, PermissionError,
    remote.SinServidor, remote.NoEncontrado,
)
CONFLICT_ERRORS = (transaction.ProyectoOcupado,)
AUDITED_ROUTES = {
    "/api/repo/instalar": "instalar", "/api/sistemas/traer": "traer del servidor",
    "/api/repo/actualizar": "actualizar", "/api/repo/quitar": "quitar",
    "/api/repo/desinstalar": "retirar", "/api/repo/flujo": "flujo",
    "/api/repo/flujo/presets/guardar": "guardar preset de flujo",
    "/api/repo/flujo/presets/activar": "activar preset de flujo",
    "/api/repo/flujo/presets/borrar": "borrar preset de flujo",
    "/api/repo/deshacer": "deshacer", "/api/repo/nomenclatura": "nomenclatura migrar",
    "/api/repo/integracion": "integraci\u00f3n de verificar", "/api/grupos/actualizar": "actualizar grupo",
    "/api/repo/memorias/nueva": "nueva memoria", "/api/repo/memorias/aprobar": "aprobar memoria",
    "/api/repo/memorias/archivar": "archivar memoria",
    "/api/grupos/aplicar-flujo": "aplicar flujo al grupo",
    "/api/catalogo/instalar-en": "instalar", "/api/flujos/aplicar": "aplicar flujo",
    "/api/flujos/traer": "traer flujo del Mercado",
    "/api/herramienta/proyectos": "actualizar proyectos", "/api/herramienta/desinstalar": "desinstalar",
    "/api/herramienta/actualizar": "actualizar herramienta", "/api/herramienta/usar": "usar versi\u00f3n",
    "/api/herramienta/anterior": "volver a la versi\u00f3n anterior", "/api/herramienta/reparar": "reparar",
    "/api/cuenta/cerrar": "cerrar sesi\u00f3n", "/api/biblioteca/sincronizar": "sincronizar biblioteca",
    "/api/creador/bajar": "bajar borrador del Creador", "/api/creador/subir": "subir borrador al Creador",
    "/api/catalogo/publicar": "publicar sistema", "/api/agente/decidir": "decidir propuesta del agente",
    "/api/conexiones/conectar": "conectar agente",
    "/api/github/guardar": "configurar respaldo en GitHub", "/api/github/quitar": "quitar respaldo en GitHub",
    "/api/github/respaldar": "respaldar en GitHub", "/api/repo/git": "subir o no uxyngraphar a git",
    "/api/conexiones/desconectar": "desconectar agente", "/api/reportes/enviar": "reportar al autor",
    "/api/mis-sistemas/eliminar": "eliminar sistema (a la papelera)",
    "/api/mis-sistemas/restaurar": "restaurar de la papelera",
    "/api/mis-sistemas/vaciar": "vaciar papelera", "/api/mis-sistemas/duplicar": "duplicar sistema",
    "/api/mis-sistemas/renombrar": "cambiar el nombre de un sistema",
    "/api/proyectos/quitar": "quitar proyecto del panel",
    "/api/mis-sistemas/archivar": "archivar en el Taller",
    "/api/catalogo/archivo/borrar": "borrar archivo de un sistema",
    "/api/catalogo/archivo/renombrar": "renombrar archivo de un sistema",
    "/api/catalogo/importar": "importar sistema (zip, archivos o carpeta)",
}
for _en_path, _es_path in _api_aliases.EN_TO_ES.items():
    if _es_path in AUDITED_ROUTES:
        AUDITED_ROUTES.setdefault(_en_path, AUDITED_ROUTES[_es_path])


class MissingField(ValueError):
    pass


class UnregisteredProject(ValueError):
    pass


class MissingConfirmation(ValueError):
    pass


ERROR_CODES = [
    (MissingField, "campo_obligatorio", ""),
    (UnregisteredProject, "proyecto_no_registrado", "registrar"),
    (MissingConfirmation, "falta_confirmacion", "confirmar"),
    (transaction.ProyectoOcupado, "proyecto_ocupado", "reintentar"),
    (remote.DePago, "de_pago", "comprar"),
    (remote.NoEncontrado, "no_encontrado", ""),
    (FileNotFoundError, "no_encontrado", ""),
    (FileExistsError, "ya_existe", ""),
    (ValueError, "pedido_invalido", ""),
]


def _no_session(exc: BaseException) -> bool:
    """Return True when PermissionError represents a missing account session (errno is None)."""
    return isinstance(exc, PermissionError) and not isinstance(exc, remote.DePago) and exc.errno is None


def error_code(exc: BaseException) -> tuple[str, str]:
    """Return (code, action) tuple for a user or conflict error."""
    import protecciones

    if isinstance(exc, protecciones.AjustesClaudeInvalidos):
        return "ajustes_claude_invalidos", "corregir_ajustes"
    if _no_session(exc):
        return "sin_sesion_cuenta", "iniciar_sesion"
    uxyn_code = getattr(exc, "codigo", None) if type(exc).__name__ in ("AgenteError", "AgentError") else None
    if isinstance(uxyn_code, str) and uxyn_code:
        return f"uxyn_{uxyn_code.lower()}", ("configurar_ia" if uxyn_code == "SIN_IA" else "reintentar")
    if isinstance(exc, PermissionError) and not isinstance(exc, remote.DePago):
        return "sin_permiso", ""
    return next(((code, action) for cls, code, action in ERROR_CODES if isinstance(exc, cls)), ("pedido_invalido", ""))


def http_status(exc: BaseException) -> int:
    """Map user/conflict exception to HTTP status code (400/401/402/403/404/409)."""
    if isinstance(exc, CONFLICT_ERRORS):
        return 409
    if isinstance(exc, remote.DePago):
        return 402
    if isinstance(exc, PermissionError):
        return 401 if _no_session(exc) else 403
    if isinstance(exc, (FileNotFoundError, remote.NoEncontrado)):
        return 404
    return 400


def _parse_int(data: dict, name: str, default: int | None = None) -> int:
    """Extract an integer field from request data (query strings arrive as text)."""
    value = data.get(name) if isinstance(data, dict) else None
    if value in (None, ""):
        if default is None:
            raise MissingField(f"falta el campo \u00ab{name}\u00bb")
        return default
    try:
        if isinstance(value, bool):
            raise ValueError
        return int(value)
    except (TypeError, ValueError):
        raise ValueError(f"el campo \u00ab{name}\u00bb debe ser un n\u00famero entero (lleg\u00f3 \u00ab{value}\u00bb)") from None


def _require_field(data: dict, name: str, expected_type: type | tuple[type, ...] | None = None):
    """Extract a required field and validate its type with a user-friendly error."""
    if not isinstance(data, dict) or data.get(name) is None:
        raise MissingField(f"falta el campo \u00ab{name}\u00bb")
    value = data[name]
    if expected_type is not None and not isinstance(value, expected_type):
        labels = {list: "una lista", str: "un texto", dict: "un objeto", bool: "verdadero o falso"}
        expected = labels.get(expected_type, getattr(expected_type, "__name__", str(expected_type))) if isinstance(expected_type, type) else "otro tipo"
        raise ValueError(f"el campo \u00ab{name}\u00bb debe ser {expected}")
    return value


def _detach_project(root: Path, with_work: bool) -> dict:
    import desinstalacion

    return desinstalacion.retirar_de_proyecto(str(root), with_work)


def _forbidden_reason(path: Path) -> str:
    """Return why a directory can never be registered as a project, or empty string if allowed."""
    path = path.resolve()
    if path.parent == path:
        return "es la ra\u00edz del sistema"
    if projects_mod.misma_carpeta(str(path), str(Path.home())):
        return "es tu carpeta personal"
    data_dir = home_mod.carpeta().resolve()
    if path == data_dir or data_dir in path.parents or path in data_dir.parents:
        return "es (o contiene) la carpeta de datos de uxyngraphar"
    return ""


def _looks_like_project(path: Path) -> bool:
    return (path / ".git").exists() or (path / repo.base.CARPETA_RAIZ).is_dir()


def check_project_folder(path: Path, data: dict | None = None) -> None:
    """Validate that a directory can be registered as a project (or is explicitly confirmed)."""
    reason = _forbidden_reason(path)
    if reason:
        raise ValueError(f"{path} {reason}: elige la carpeta de un proyecto")
    if not _looks_like_project(path) and str((data or {}).get("confirmar") or "") != path.name:
        raise ValueError(
            f"{path} no es un repositorio git ni tiene uxyngraphar: si de verdad es un proyecto, "
            f"conf\u00edrmalo enviando \u00abconfirmar\u00bb: \u00ab{path.name}\u00bb"
        )


def _repo_root(data: dict, writable: bool = False) -> Path:
    """Resolve the project directory from request data; require registration when writable."""
    raw = str((data or {}).get("repo") or "").strip()
    if not raw:
        raise MissingField("falta el campo \u00abrepo\u00bb")
    path = Path(raw).expanduser()
    if not path.is_dir():
        raise ValueError("indica la carpeta de un proyecto que exista")
    path = path.resolve()
    if writable:
        reason = _forbidden_reason(path)
        if reason:
            raise ValueError(f"{path} {reason}: no se puede cambiar")
        if not projects_mod.registrado(str(path)):
            raise UnregisteredProject(
                f"{path} no est\u00e1 en \u00abMis proyectos\u00bb: a\u00f1\u00e1delo primero (bot\u00f3n \u00abA\u00f1adirlo a mis proyectos\u00bb o "
                f"\u00abuxyngraphar proyectos agregar {path}\u00bb)"
            )
    return path


def _require_confirmation(root: Path, data: dict, action: str) -> None:
    """Require 'confirmar' matching the project folder name for destructive operations."""
    if str(data.get("confirmar") or "") != root.name:
        raise MissingConfirmation(
            f"{action}: confirma enviando \u00abconfirmar\u00bb: \u00ab{root.name}\u00bb (el nombre de la carpeta del proyecto)"
        )


def _writable_root(data: dict, action: str = "", destructive: bool = False) -> Path:
    root = _repo_root(data, writable=True)
    if destructive:
        _require_confirmation(root, data, action)
    return root


def _read_flow_readonly(root: Path) -> dict:
    """Read flujo.uxyn.json or return the initial flow in memory without writing."""
    return generate.leer_flujo(root) if generate.ruta_flujo(root).is_file() else dict(generate.esp.FLUJO_INICIAL)


def _repo_status(data: dict) -> dict:
    root = _repo_root(data)
    out: dict = {
        "ruta": str(root), "nombre": root.name, "sistemas": repo.estado(root),
        "flujo": None, "registrado": projects_mod.registrado(str(root)),
    }
    import vocabulario

    out["vocabulario_pendiente"] = vocabulario.pendientes(root)
    out["memorias_propuestas"] = __import__("memorias_repo").propuestas(root)
    if out["sistemas"] or generate.ruta_flujo(root).is_file():
        out["flujo"] = _read_flow_readonly(root)
    return out


def _save_flow(data: dict) -> dict:
    errors = generate.guardar_flujo(_writable_root(data), _require_field(data, "flujo", dict))
    if errors:
        raise ValueError("; ".join(errors))
    return {"errores": []}


def _project_presets(data: dict) -> list:
    return generate.listar_flujos_proyecto(_repo_root(data))


def _save_project_preset(data: dict) -> dict:
    fid = generate.guardar_flujo_proyecto(
        _writable_root(data), _require_field(data, "nombre", str),
        str(data.get("descripcion") or ""), data.get("id") or None,
    )
    return {"id": fid}


def _activate_project_preset(data: dict) -> dict:
    return generate.activar_flujo_proyecto(_writable_root(data), _require_field(data, "id", str))


def _delete_project_preset(data: dict) -> dict:
    generate.borrar_flujo_proyecto(_writable_root(data), _require_field(data, "id", str))
    return {"ok": True}


def _welcome(_data: dict) -> dict:
    info = home_mod.leer_json("ultima-instalacion.json", {})
    home_str = str(home_mod.carpeta())
    return {**info, "en_path": tool_mod.ar.en_path(tool_mod.ar.carpeta_bin(home_str)), "accesos": tool_mod.accesos()}


def version() -> dict:
    return {"version": tool_mod.version(), "instalada": tool_mod.instalada()}


def _server_search(data: dict) -> dict:
    """Search the remote governance-systems server (falls back gracefully when offline)."""
    import fuentes

    out: dict[str, Any] = {"servidor": None, "error": "", "sistemas": [], "locales": fuentes.locales()}
    try:
        out["servidor"] = remote.servidor()
        out["sistemas"] = remote.buscar(str(data.get("q") or ""), str(data.get("familia") or ""))
    except (remote.SinServidor, ValueError) as exc:
        out["error"] = str(exc)
    cached = (
        {(m.parent.parent.parent.name, m.parent.parent.name, m.parent.name)
         for m in remote.cache().glob(f"*/*/*/{remote.MARCA_COMPLETO}")}
        if remote.cache().is_dir() else set()
    )
    for item in out["sistemas"]:
        item["traido"] = sorted(v for e, i, v in cached if e == item.get("editor") and i == item.get("id"))
    return out


_SYNC_STATE: dict[str, Any] = {"en_curso": False, "cuando": None, "resultado": None, "error": ""}
_SYNC_LOCK = threading.Lock()

# 1.x compatibility aliases
casa, generar, herramienta, proyectos, remoto, transaccion = home_mod, generate, tool_mod, projects_mod, remote, transaction
ERRORES_USUARIO, ERRORES_CONFLICTO, AUDITADAS = USER_ERRORS, CONFLICT_ERRORS, AUDITED_ROUTES
FaltaCampo, ProyectoNoRegistrado, FaltaConfirmacion = MissingField, UnregisteredProject, MissingConfirmation
CODIGOS, _sin_sesion, codigo_error, estado_http = ERROR_CODES, _no_session, error_code, http_status
_entero, _campo, _retirar, _prohibida = _parse_int, _require_field, _detach_project, _forbidden_reason
_parece_proyecto, comprobar_carpeta, _confirmado = _looks_like_project, check_project_folder, _require_confirmation
_flujo_sin_escribir, _estado_repo, _guardar_flujo = _read_flow_readonly, _repo_status, _save_flow
_presets_proyecto, _guardar_preset_proyecto = _project_presets, _save_project_preset
_activar_preset_proyecto, _borrar_preset_proyecto = _activate_project_preset, _delete_project_preset
_bienvenida, _servidor, _SINCRONIA, _CANDADO_SINCRONIA = _welcome, _server_search, _SYNC_STATE, _SYNC_LOCK


def _raiz(datos: dict, escribir: bool = False) -> Path:
    return _repo_root(datos, writable=escribir)


def _escribible(d: dict, accion: str = "", destructiva: bool = False) -> Path:
    return _writable_root(d, action=accion, destructive=destructiva)
