"""Panel API handlers for project removal, folders, tags, and trash actions."""
from __future__ import annotations

import catalogo as catalog

from . import panel_routes_helpers as _helpers
from .panel_routes_helpers import MissingConfirmation, _require_field

globals().update({k: v for k, v in vars(_helpers).items() if not k.startswith("__")})


def _remove_project(path: str, payload: dict | None = None) -> dict:
    """Unlink project by default; with {'todo': true} also removes uxyngraphar files (requires confirmation)."""
    remove_all = bool(payload and payload.get("todo") is True)
    if remove_all and not payload.get("confirmar"):  # type: ignore[union-attr]
        raise MissingConfirmation("quitar todo lo de uxyngraphar del proyecto: confirma con \u00abconfirmar\u00bb")
    return __import__("quitar_proyecto").quitar(path, remove_all)


def _project_folder(payload: dict) -> dict:
    org = __import__("organizacion")
    action = _require_field(payload, "accion", str)
    if action == "crear":
        return org.crear_carpeta(_require_field(payload, "nombre", str), payload.get("color"))
    if action == "cambiar":
        return org.cambiar_carpeta(_require_field(payload, "id", str), payload.get("nombre"), payload.get("color"))
    if action == "borrar":
        return org.borrar_carpeta(_require_field(payload, "id", str))
    raise ValueError(f"acci\u00f3n desconocida \u00ab{action}\u00bb: crear, cambiar o borrar")


def _system_folder(payload: dict) -> dict:
    ms = __import__("mis_sistemas")
    action = _require_field(payload, "accion", str)
    if action == "crear":
        return ms.crear_carpeta(_require_field(payload, "nombre", str), payload.get("padre") or None)
    if action == "renombrar":
        return ms.renombrar_carpeta(_require_field(payload, "id", str), _require_field(payload, "nombre", str))
    if action == "mover":
        return ms.mover_carpeta(_require_field(payload, "id", str), payload.get("padre") or None, payload.get("antes") or None)
    if action == "borrar":
        inside = ms.contenido_carpeta(_require_field(payload, "id", str))
        if (inside["sistemas"] or inside["carpetas"]) and payload.get("confirmar") is not True:
            raise MissingConfirmation(
                f"la carpeta tiene {len(inside['sistemas'])} sistema(s) y {inside['carpetas']} subcarpeta(s); "
                "conf\u00edrmalo: los sistemas pasan a la ra\u00edz y no se borra ninguno"
            )
        return ms.borrar_carpeta(payload["id"], confirmar=True)
    raise ValueError(f"acci\u00f3n desconocida \u00ab{action}\u00bb: crear, renombrar, mover o borrar")


def _delete_from_system(payload: dict) -> dict:
    system_id, rel = _require_field(payload, "id", str), _require_field(payload, "rel", str)
    if payload.get("carpeta") is True:
        deleted = catalog.borrar_carpeta_de_sistema(system_id, rel)
    else:
        catalog.borrar_archivo(system_id, rel)
        deleted = [rel]
    return {"borrados": deleted, "errores": __import__("especificacion").validar_sistema(catalog.carpeta(system_id))}


def _empty_trash(payload: dict) -> int:
    if payload.get("confirmar") is not True:
        raise MissingConfirmation("vaciar la papelera borra para siempre: conf\u00edrmalo")
    return __import__("mis_sistemas").vaciar(payload.get("entrada") or None)


def _tag_action(payload: dict) -> dict:
    org = __import__("organizacion")
    action = _require_field(payload, "accion", str)
    if action == "crear":
        return org.crear_etiqueta(_require_field(payload, "nombre", str), payload.get("color"))
    if action == "cambiar":
        return org.cambiar_etiqueta(_require_field(payload, "nombre", str), payload.get("nuevo"), payload.get("color"))
    if action == "borrar":
        return org.borrar_etiqueta(_require_field(payload, "nombre", str))
    raise ValueError(f"acci\u00f3n desconocida \u00ab{action}\u00bb: crear, cambiar o borrar")


# 1.x compatibility aliases
_quitar_proyecto, _carpeta, _carpeta_sistemas = _remove_project, _project_folder, _system_folder
_borrar_de_sistema, _vaciar_papelera, _etiqueta = _delete_from_system, _empty_trash, _tag_action
