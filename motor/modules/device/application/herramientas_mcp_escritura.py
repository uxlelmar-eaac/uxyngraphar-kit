"""Handlers MCP de escritura confirmada."""

from __future__ import annotations

import generar
import nucleo
import repo

import especificacion as esp

from .herramientas_mcp_nucleo import base, _humano_ok, _json, _proyecto


def _instalar_sistema(argumentos: dict) -> str:
    raiz = _proyecto()
    ids = [str(x).strip() for x in (argumentos.get("ids") or []) if str(x).strip()]
    if not ids:
        raise ValueError("Indica ids: lista de sistemas a instalar.")
    frase = "INSTALAR " + ",".join(ids)
    _humano_ok(argumentos, frase)
    base_id = str(argumentos.get("base") or "").strip() or None
    instalados = repo.instalar(raiz, ids, sistema_base=base_id)
    return _json({"instalados": instalados, "proyecto": str(raiz)})


def _actualizar_sistema(argumentos: dict) -> str:
    raiz = _proyecto()
    ids_raw = argumentos.get("ids")
    ids = [str(x).strip() for x in (ids_raw or []) if str(x).strip()] if isinstance(ids_raw, list) else None
    forzar = bool(argumentos.get("forzar"))
    frase = "ACTUALIZAR " + (",".join(ids) if ids else "TODOS") + (";FORZAR" if forzar else "")
    _humano_ok(argumentos, frase)
    hechos = repo.actualizar(raiz, ids, forzar=forzar)
    return _json({"actualizados": hechos, "proyecto": str(raiz)})


def _quitar_sistema(argumentos: dict) -> str:
    raiz = _proyecto()
    pid = str(argumentos.get("id") or "").strip()
    if not pid:
        raise ValueError("Indica id del sistema a quitar.")
    con_trabajo = bool(argumentos.get("con_trabajo"))
    frase = f"QUITAR {pid}" + (";TRABAJO" if con_trabajo else "")
    _humano_ok(argumentos, frase)
    repo.quitar(raiz, pid, con_trabajo=con_trabajo)
    return _json({"quitado": pid, "con_trabajo": con_trabajo, "proyecto": str(raiz)})


def _reparar_proyecto(argumentos: dict) -> str:
    raiz = _proyecto()
    _humano_ok(argumentos, "REPARAR")
    hechos = repo.reparar(raiz)
    return _json({"reparados": hechos, "proyecto": str(raiz)})


def _cambiar_flujo(argumentos: dict) -> str:
    raiz = _proyecto()
    generar.flujo_inicial(raiz)
    actual = generar.leer_flujo(raiz)
    cambios: dict = {}
    if argumentos.get("modo") is not None:
        cambios["modo"] = str(argumentos.get("modo") or "").strip()
    if argumentos.get("leer_por_defecto") is not None:
        cambios["leer_por_defecto"] = list(argumentos.get("leer_por_defecto") or [])
    if argumentos.get("secuencia") is not None:
        cambios["secuencia"] = list(argumentos.get("secuencia") or [])
    if "trabajar_con" in argumentos:
        tw = argumentos.get("trabajar_con")
        cambios["trabajar_con"] = None if tw in ("-", "", None) else str(tw)
    if not cambios:
        raise ValueError("Indica al menos un campo: modo, leer_por_defecto, secuencia o trabajar_con.")
    frase = "CAMBIAR_FLUJO " + ",".join(sorted(cambios))
    _humano_ok(argumentos, frase)
    nuevo = {**{k: v for k, v in actual.items() if k != "preset"}, **cambios}
    errores = generar.guardar_flujo(raiz, nuevo)
    if errores:
        raise ValueError("flujo.uxyn.json no cambió:\n  " + "\n  ".join(errores))
    return _json({"flujo": generar.leer_flujo(raiz), "proyecto": str(raiz)})


def _regenerar_indice(argumentos: dict) -> str:
    raiz = _proyecto()
    _humano_ok(argumentos, "REGENERAR_INDICE")
    generar.regenerar(raiz)
    return _json({"ok": True, "indice": str(raiz / base.CARPETA_RAIZ / esp.INDICE), "proyecto": str(raiz)})


def _marcar_alertas_vistas(argumentos: dict) -> str:
    _humano_ok(argumentos, "MARCAR_ALERTAS")
    nucleo.marcar_alertas_vistas()
    return _json({"ok": True, "mensaje": "Alertas marcadas como vistas."})
