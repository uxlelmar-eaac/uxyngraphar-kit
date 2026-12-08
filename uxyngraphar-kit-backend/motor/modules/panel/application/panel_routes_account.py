"""Panel API handlers for account, library sync, creator AI, imports, reports, and projects."""
from __future__ import annotations

import creator

import threading
import time
from pathlib import Path
from typing import Any

import catalog
import projects as projects_mod
import remote
import repo

from . import panel_routes_helpers as _helpers
from .panel_routes_helpers import (
    CONFLICT_ERRORS,
    USER_ERRORS,
    MissingField,
    _SYNC_LOCK,
    _SYNC_STATE,
    _repo_root,
    _require_field,
    _writable_root,
    check_project_folder,
)

globals().update({k: v for k, v in vars(_helpers).items() if not k.startswith("__")})

UXYN_ON_WEB = (
    "uxyn_en_la_web: el chat de uxyn ya no corre en el panel del kit (desde 1.7.0). "
    "\u00c1brelo en https://app.uxyngraphar.com ; aqu\u00ed conecta tu agente local en Agentes (MCP)."
)


def _account_status(payload: dict) -> dict:
    """Return account connection status; when 'comprobar' is set, verifies session against server."""
    data = remote.sesion()
    out: dict[str, Any] = {
        "servidor": None, "tipo": data.get("tipo") or "ninguna",
        "usuario": data.get("usuario"), "equipo": data.get("equipo"), "valida": None, "error": "",
    }
    try:
        out["servidor"] = remote.servidor()
    except remote.SinServidor as exc:
        out["error"] = str(exc)
    if data.get("tipo") == "sesion" and payload.get("comprobar"):
        try:
            me = remote.quien_soy()
            out.update(usuario=me.get("usuario"), equipo=me.get("equipo"), valida=True)
        except PermissionError:
            out["valida"] = False
        except remote.SinServidor as exc:
            out["error"] = str(exc)
    return out


def _account_poll(payload: dict) -> dict:
    res = remote.consultar_codigo(_require_field(payload, "codigo_dispositivo", str))
    if res["estado"] == "aprobado":
        sync_in_background()
    return res


def _sync_worker() -> None:
    import fuentes

    try:
        res = fuentes.sincronizar_biblioteca()
        _SYNC_STATE.update(resultado=res, error="")
    except (remote.SinServidor, PermissionError, OSError, ValueError) as exc:
        _SYNC_STATE["error"] = str(exc)
    finally:
        _SYNC_STATE.update(en_curso=False, cuando=time.time())


def sync_in_background(wait: bool = False) -> bool:
    """Start library sync in a daemon thread when signed in and idle. Never touches repos."""
    if remote.sesion().get("tipo") != "sesion":
        return False
    with _SYNC_LOCK:
        if _SYNC_STATE["en_curso"]:
            return False
        _SYNC_STATE["en_curso"] = True
    thread = threading.Thread(target=_sync_worker, daemon=True, name="uxy-sincronizar")
    thread.start()
    if wait:
        thread.join()
    return True


def _library_status(_payload: dict) -> dict:
    """Return cached library systems and latest background sync status."""
    data = remote.sesion()
    systems = []
    for item in remote._sistemas_biblioteca():  # noqa: SLF001
        ver = (item["versiones"] or [{}])[0].get("version")
        systems.append({
            "editor": item["editor"], "id": item["id"], "titulo": item["titulo"], "version": ver,
            "origen": item.get("origen"), "de_pago": item.get("de_pago"), "privado": item.get("privado"),
            "traido": bool(ver and remote.en_cache(item["editor"], item["id"], ver)),
        })
    return {
        "sesion": data.get("tipo") == "sesion", "usuario": data.get("usuario"), "sistemas": systems,
        **{k: _SYNC_STATE[k] for k in ("en_curso", "cuando", "resultado", "error")},
    }


def _library_sync(payload: dict) -> dict:
    if remote.sesion().get("tipo") != "sesion":
        raise PermissionError("sin sesi\u00f3n: inicia sesi\u00f3n en la tarjeta \u00abCuenta\u00bb para sincronizar tu biblioteca")
    sync_in_background(wait=bool(payload.get("esperar")))
    return _library_status(payload)


def _creator_sync(action: str, payload: dict) -> dict:
    import creador

    keep = payload.get("conservar") or None
    if keep not in (None, "web", "local"):
        raise ValueError("conservar: web o local")
    try:
        return (creator.bajar if action == "bajar" else creator.subir)(_require_field(payload, "slug", str), keep)
    except creator.Conflicto as exc:
        return {"conflicto": True, "slug": exc.slug, "revision_web": exc.revision_web, "diferencias": exc.diferencias}


def _ai_params(payload: dict) -> tuple[str, str]:
    return _require_field(payload, "proveedor", str), str(payload.get("modelo") or "")


def _creator_improve(payload: dict) -> dict:
    import local_ai

    system_id, rel = _require_field(payload, "id", str), _require_field(payload, "rel", str)
    original = payload["contenido"] if isinstance(payload.get("contenido"), str) else catalog.leer_archivo(system_id, rel)
    res = local_ai.mejorar(*_ai_params(payload), rel, original, str(payload.get("instruccion") or ""))
    return {"id": system_id, "rel": rel, "original": original, "propuesta": res["propuesta"], "modelo": res["modelo"]}


def _improve_fragment(payload: dict) -> dict:
    """Rewrite a selected file fragment using AI with the full file as context."""
    import local_ai

    system_id = _require_field(payload, "id", str)
    rel = _require_field(payload, "rel", str)
    fragment = _require_field(payload, "fragmento", str)
    provider, model = _ai_params(payload)
    if provider == "agente":
        provider, model = "servidor", ""
    res = local_ai.mejorar_fragmento(
        provider, model, rel, catalog.leer_archivo(system_id, rel), fragment, str(payload.get("instruccion") or ""),
    )
    return {"id": system_id, "rel": rel, "fragmento": fragment, "propuesta": res["propuesta"], "modelo": res["modelo"]}


def _creator_review(payload: dict) -> dict:
    import creador
    import local_ai

    system_id = _require_field(payload, "id", str)
    return local_ai.revisar(*_ai_params(payload), creator.leer(catalog.catalogo(), system_id))


def _creator_chat(payload: dict) -> dict:
    import creador
    import local_ai

    system_id = _require_field(payload, "id", str)
    files = creator.leer(catalog.catalogo(), system_id)
    context = "\n\n".join(f"=== {rel} ===\n{txt}" for rel, txt in sorted(files.items()))[:60_000]
    if payload.get("simulador"):
        sys_prompt = (
            "Act\u00faa como el agente que trabaja con este sistema de gobernanza: sigue sus reglas, l\u00edmites y "
            "permisos al pie de la letra y dilo cuando algo no te lo permite."
        )
    else:
        sys_prompt = "Ayudas a escribir este sistema de gobernanza de uxyngraphar. Responde en espa\u00f1ol, breve y concreto."
    provider, model = _ai_params(payload)
    return local_ai.completar(
        provider, list(_require_field(payload, "mensajes", list)),
        f"{sys_prompt}\n\nArchivos del sistema:\n{context}", model,
    )


def _conflict_payload(exc) -> dict:
    return {"conflicto": True, "slug": exc.slug, "revision_web": exc.revision_web, "diferencias": exc.diferencias}


def _uxyn_retired(_payload: dict | None = None) -> dict:
    """Stable error for legacy clients still calling retired /api/agente/* routes."""
    raise ValueError(UXYN_ON_WEB)


def _agent_turn(payload: dict) -> dict:
    return _uxyn_retired(payload)


def _agent_decide(payload: dict) -> dict:
    return _uxyn_retired(payload)


def _web_draft(slug: str) -> dict:
    """Fetch a web draft with all its files for read-only inspection in Workshop."""
    import creador

    if not __import__("uxyn_base").ID_VALIDO.match(slug):
        raise ValueError(f"borrador inv\u00e1lido \u00ab{slug}\u00bb")
    revision, files = creator._web(slug)
    return {"slug": slug, "revision": revision, "rutas": sorted(files), "archivos": files}


def _import_system(payload: dict) -> dict:
    """Create or adapt a governance system from a zip, file list, or local folder."""
    import base64
    import importar

    if payload.get("zip"):
        try:
            files = importar.desde_zip(base64.b64decode(str(payload["zip"]), validate=True))
        except ValueError as exc:
            raise ValueError(f"zip: {exc}") from None
    elif payload.get("archivos"):
        files = importar.desde_lista(_require_field(payload, "archivos", list))
    elif payload.get("carpeta"):
        files = importar.desde_carpeta(Path(_require_field(payload, "carpeta", str)))
    else:
        raise ValueError("manda \u00abzip\u00bb, \u00abarchivos\u00bb o \u00abcarpeta\u00bb")
    return importar.importar(
        files, pid=str(payload.get("id") or "").strip(), titulo=str(payload.get("titulo") or "").strip(),
        descripcion=str(payload.get("descripcion") or "").strip(), familia=str(payload.get("familia") or ""),
        aplicar=payload.get("aplicar", True) is not False, nombre_origen=str(payload.get("nombre") or ""),
        modo=str(payload.get("modo") or "auto"),
    )


def _market_flows() -> dict:
    try:
        res = remote._json("/flujos")  # noqa: SLF001
        return {"flujos": res.get("flujos", []) if isinstance(res, dict) else []}
    except (remote.SinServidor, remote.NoEncontrado, OSError, ValueError) as exc:
        return {"flujos": [], "error": str(exc)}


def _report_action(payload: dict, send: bool) -> dict:
    """Build report preview or send it to the system author."""
    import reports

    data = reports.armar(
        _require_field(payload, "ref", str), _require_field(payload, "tipo", str),
        _require_field(payload, "texto", str), _repo_root(payload) if payload.get("repo") else None,
    )
    out = {"datos": data, "vista_previa": reports.vista_previa(data)}
    return {**out, **reports.enviar(data)} if send else out


def _install_into(path: str, ids: list[str]) -> dict:
    """Install missing systems from the list into a registered project."""
    row = {"ruta": path, "instalados": [], "error": ""}
    try:
        root = _repo_root({"repo": path}, writable=True)
        missing = [sid for sid in ids if not repo.carpeta_instalada(root, sid).exists()]
        row["instalados"] = repo.instalar(root, missing) if missing else []
    except USER_ERRORS + CONFLICT_ERRORS as exc:
        row["error"] = str(exc)
    return row


def _diagnostics(payload: dict) -> dict:
    import diagnostics as diagnostico

    data = diagnostico.informe()
    return diagnostico.anonimizar(data) if payload.get("anonimizar") else data


def _integration_action(payload: dict) -> dict:
    import integration as integracion

    root = _writable_root(payload)
    kind, action = _require_field(payload, "tipo", str), _require_field(payload, "accion", str)
    if action not in ("agregar", "quitar"):
        raise ValueError("accion: agregar o quitar")
    integracion.agregar(root, kind) if action == "agregar" else integracion.quitar(root, kind)
    return integracion.estado(root)


def _registered_paths(paths: list) -> list[str]:
    """Validate that every path in the list is a registered writable project."""
    return [str(_repo_root({"repo": p}, writable=True)) for p in paths]


def _add_projects(payload: dict) -> list[str]:
    paths = list(payload.get("rutas") or ([payload["ruta"]] if payload.get("ruta") else []))
    if not paths:
        raise MissingField("falta el campo \u00abrutas\u00bb")
    for raw in paths:
        path = Path(str(raw or "")).expanduser()
        if path.is_dir():
            check_project_folder(path.resolve(), payload if len(paths) == 1 else None)
    return projects_mod.agregar(paths)


# 1.x compatibility aliases
UXYN_EN_LA_WEB = UXYN_ON_WEB
_cuenta, _cuenta_consultar, _sincronizar = _account_status, _account_poll, _sync_worker
_biblioteca, _biblioteca_sincronizar, _creador_sincronizar = _library_status, _library_sync, _creator_sync
_ia, _creador_mejorar, _mejorar_fragmento = _ai_params, _creator_improve, _improve_fragment
_creador_revisar, _creador_chat, _conflicto = _creator_review, _creator_chat, _conflict_payload
_uxyn_retirado, _agente_turno, _agente_decidir = _uxyn_retired, _agent_turn, _agent_decide
_borrador_web, _importar, _flujos_mercado = _web_draft, _import_system, _market_flows
_instalar_en, _diagnostico, _integracion, _registrados, _agregar = (
    _install_into, _diagnostics, _integration_action, _registered_paths, _add_projects,
)


def sincronizar_en_fondo(esperar: bool = False) -> bool:
    return sync_in_background(wait=esperar)


def _reporte(d: dict, enviar: bool) -> dict:
    return _report_action(d, send=enviar)
