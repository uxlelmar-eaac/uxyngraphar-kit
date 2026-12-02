"""Comprobación de integridad del núcleo inmutable (sistemas, recibos, alertas)."""
from __future__ import annotations

from pathlib import Path

import especificacion as esp
import generar
import protecciones

from .nucleo import _editor_de, _sha_indice, _sha_integridad, leer_recibo, registrar_alerta

base = esp.base


def _comprobar_sistema(raiz: Path, carpeta: Path, *, red: bool = False) -> dict:
    """Informe de un sistema instalado."""
    informe_int = base.comprobar_integridad(carpeta)
    ok_archivos = base.integro(informe_int)
    m: dict = {}
    try:
        m = base.leer_manifiesto(carpeta)
    except (OSError, ValueError, KeyError) as e:
        return {
            "id": carpeta.name,
            "ok": False,
            "integro": False,
            "sin_recibo": True,
            "recibo_roto": False,
            "indice_desalineado": False,
            "integridad": informe_int,
            "errores": [f"manifiesto: {e}"],
            "avisos": [],
        }
    editor = _editor_de(m)
    version = str(m.get("version") or "")
    pid = m.get("id") or carpeta.name
    sha_int = _sha_integridad(carpeta)
    recibo = leer_recibo(raiz, editor, pid, version)
    sin_recibo = recibo is None
    recibo_roto = False
    indice_desalineado = False
    errores: list[str] = list(informe_int.get("errores") or [])
    avisos: list[str] = []

    if not ok_archivos:
        errores.append("archivos no coinciden con integridad.uxyn.json")

    if sin_recibo:
        avisos.append("sin recibo externo (se generará al reparar/actualizar o con asegurar_recibos)")
    elif sha_int and recibo.get("sha256_integridad") != sha_int:
        recibo_roto = True
        errores.append("recibo: sha256 de integridad.uxyn.json no coincide (posible reescritura a juego)")

    if red and recibo and isinstance(recibo.get("sha256"), str) and recibo["sha256"]:
        del_indice = _sha_indice(editor, pid, version)
        if del_indice and del_indice != recibo["sha256"]:
            indice_desalineado = True
            avisos.append("sha256 del recibo no coincide con el índice del servidor")

    # Sin recibo: aviso, no bloqueo. Recibo roto o archivos alterados: no íntegro.
    return {
        "id": pid,
        "editor": editor,
        "version": version,
        "ok": ok_archivos and not recibo_roto,
        "integro": ok_archivos and not recibo_roto,
        "sin_recibo": sin_recibo,
        "recibo_roto": recibo_roto,
        "indice_desalineado": indice_desalineado,
        "integridad": informe_int,
        "errores": errores,
        "avisos": avisos,
    }


def _protecciones_desalineadas(raiz: Path) -> str | None:
    try:
        instalados = generar.instalados(raiz)
        cfg = protecciones.leer_ajustes_claude(raiz / protecciones.CLAUDE) if (raiz / protecciones.CLAUDE).is_file() else {}
        deny = set(cfg.get("permissions", {}).get("deny", []))
        faltan = [r for r in protecciones.reglas_deny(instalados) if r not in deny]
        if faltan:
            return f"faltan {len(faltan)} reglas deny"
    except (ValueError, OSError) as e:
        return str(e)
    return None


def comprobar(raiz: Path, id: str | None = None, *, red: bool = False, alertar: bool = True) -> dict:
    """Punto único: integridad + recibo + (opcional) índice + flujo + protecciones.

    Devuelve:
      {proyecto, ok, sistemas: [...], flujo_cambiado, protecciones, alertas_emitidas}
    """
    raiz = Path(raiz).resolve()
    sistemas_dir = raiz / base.CARPETA_SISTEMAS_DE_GOBERNANZA
    ids: list[str]
    if id:
        ids = [id]
    else:
        ids = [m["id"] for m in generar.instalados(raiz)] if sistemas_dir.is_dir() else []

    sistemas = []
    for pid in ids:
        carpeta = sistemas_dir / pid
        if not carpeta.is_dir():
            sistemas.append({
                "id": pid, "ok": False, "integro": False, "sin_recibo": True, "recibo_roto": False,
                "indice_desalineado": False, "integridad": {}, "errores": ["no instalado"], "avisos": [],
            })
            continue
        sistemas.append(_comprobar_sistema(raiz, carpeta, red=red))

    flujo_cambiado = bool(base.flujo_cambiado_fuera(raiz))
    prot = _protecciones_desalineadas(raiz)

    if alertar:
        for s in sistemas:
            if s.get("recibo_roto") or (not s.get("integro") and s.get("errores")):
                registrar_alerta(
                    "integridad",
                    f"SISTEMA ALTERADO: {s['id']}. Reinstala desde el panel o `uxyngraphar actualizar`.",
                    proyecto=str(raiz),
                    sistema=s["id"],
                    detalle=s.get("errores") or [],
                )
        if flujo_cambiado:
            registrar_alerta(
                "flujo",
                f"flujo.uxyn.json de {raiz.name} cambió fuera del motor.",
                proyecto=str(raiz),
            )
        if prot:
            registrar_alerta(
                "protecciones",
                f"{raiz.name}: protecciones {prot}",
                proyecto=str(raiz),
            )

    ok = all(s.get("integro") for s in sistemas) and not any(s.get("recibo_roto") for s in sistemas)
    return {
        "proyecto": str(raiz),
        "ok": ok,
        "sistemas": sistemas,
        "flujo_cambiado": flujo_cambiado,
        "protecciones": prot or "al día",
    }


def mensaje_sistema_alterado(pid: str) -> str:
    return (
        f"SISTEMA ALTERADO: «{pid}». Detente y avisa a la persona; no lo repares tú. "
        "Reinstala desde el panel o con `uxyngraphar actualizar` / `uxyngraphar reparar --proyectos`."
    )