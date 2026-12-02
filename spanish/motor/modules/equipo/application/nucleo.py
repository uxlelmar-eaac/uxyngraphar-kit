"""Núcleo inmutable: un solo punto de comprobación de integridad, recibos externos y alertas.

El manifiesto `integridad.uxyn.json` vive *dentro* del sistema; el recibo vive fuera
(`~/.uxyngraphar/recibos/…`) para detectar si alguien reescribe el manifiesto a juego con
archivos tocados. `comprobar` lo usan CLI, panel, MCP y ganchos.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from pathlib import Path

import casa
import especificacion as esp
import generar

base = esp.base

CARPETA_RECIBOS = "recibos"
CARPETA_ALERTAS = "alertas"
ARCHIVO_ALERTAS = "alertas/alertas.jsonl"
MAX_ALERTAS_BYTES = 1024 * 1024
_candado = threading.Lock()


def _huella_proyecto(raiz: Path) -> str:
    return hashlib.sha256(str(Path(raiz).resolve()).encode("utf-8")).hexdigest()[:12]


def carpeta_recibos(raiz: Path) -> Path:
    raiz = Path(raiz).resolve()
    return casa.carpeta() / CARPETA_RECIBOS / f"{raiz.name}-{_huella_proyecto(raiz)}"


def _seguro_nombre(s: str) -> str:
    return "".join(c if c.isalnum() or c in "-._" else "_" for c in str(s))


def ruta_recibo(raiz: Path, editor: str, pid: str, version: str) -> Path:
    return carpeta_recibos(raiz) / f"{_seguro_nombre(editor)}_{_seguro_nombre(pid)}_{_seguro_nombre(version)}.json"


def _editor_de(manifiesto: dict) -> str:
    ed = manifiesto.get("editor")
    return ed if isinstance(ed, str) and ed.strip() else "uxyngraphar"


def _sha_integridad(sistema: Path) -> str | None:
    ruta = Path(sistema) / base.INTEGRIDAD
    if not ruta.is_file():
        return None
    return base.sha256(ruta)


def _sha_artefacto_cache(editor: str, pid: str, version: str) -> str | None:
    """Lee la marca de la caché remota si existe (sin red)."""
    try:
        import remoto
        marca = remoto.cache() / editor / pid / version / remoto.MARCA_COMPLETO
        if not marca.is_file():
            return None
        datos = json.loads(marca.read_text(encoding="utf-8"))
        sha = datos.get("sha256")
        return sha if isinstance(sha, str) and sha else None
    except (OSError, ValueError, AttributeError, ImportError):
        return None


def _sha_indice(editor: str, pid: str, version: str) -> str | None:
    """Contrasta con el índice en caché (o fresco si hay red). No lanza si no hay red."""
    try:
        import remoto
        try:
            datos = remoto.indice(refrescar=False)
        except remoto.SinServidor:
            return None
        for s in datos.get("sistemas") or []:
            if s.get("id") != pid or s.get("editor", "uxyngraphar") != editor:
                continue
            for v in s.get("versiones") or []:
                if v.get("version") == version and isinstance(v.get("sha256"), str):
                    return v["sha256"] or None
    except Exception:  # noqa: BLE001 — contraste opcional
        return None
    return None


def escribir_recibo(
    raiz: Path,
    sistema: Path | None = None,
    *,
    pid: str | None = None,
    origen: str = "motor",
    sha256_artefacto: str | None = None,
) -> Path | None:
    """Persiste el recibo tras instalar/actualizar. No falla la operación si el disco no deja escribir."""
    raiz = Path(raiz).resolve()
    carpeta = Path(sistema) if sistema else None
    if carpeta is None and pid:
        carpeta = raiz / base.CARPETA_SISTEMAS_DE_GOBERNANZA / pid
    if carpeta is None or not base.tiene_manifiesto(carpeta):
        return None
    m = base.leer_manifiesto(carpeta)
    editor = _editor_de(m)
    version = str(m.get("version") or "")
    sha_int = _sha_integridad(carpeta)
    if not sha_int:
        return None
    if sha256_artefacto is None:
        sha256_artefacto = _sha_artefacto_cache(editor, m["id"], version)
    recibo = {
        "formato": 1,
        "editor": editor,
        "id": m["id"],
        "version": version,
        "sha256": sha256_artefacto,
        "sha256_integridad": sha_int,
        "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "origen": origen,
        "proyecto": str(raiz),
    }
    destino = ruta_recibo(raiz, editor, m["id"], version)
    try:
        destino.parent.mkdir(parents=True, exist_ok=True)
        tmp = destino.with_suffix(".tmp")
        tmp.write_text(json.dumps(recibo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, destino)
        return destino
    except OSError:
        return None


def leer_recibo(raiz: Path, editor: str, pid: str, version: str) -> dict | None:
    ruta = ruta_recibo(raiz, editor, pid, version)
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return datos if isinstance(datos, dict) else None


def registrar_alerta(tipo: str, mensaje: str, *, proyecto: str = "", sistema: str = "", **extra) -> None:
    """Cola local de alertas (portada / MCP). Nunca hace fallar al llamante."""
    linea = {
        "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "tipo": tipo,
        "mensaje": mensaje,
        "proyecto": proyecto,
        "sistema": sistema,
        "vista": False,
        **extra,
    }
    if not casa.carpeta().is_dir() and not os.environ.get("UXYNGRAPHAR_HOME"):
        return
    try:
        with _candado:
            casa.carpeta().mkdir(parents=True, exist_ok=True)
            destino = casa.carpeta() / ARCHIVO_ALERTAS
            destino.parent.mkdir(parents=True, exist_ok=True)
            if destino.is_file() and destino.stat().st_size > MAX_ALERTAS_BYTES:
                os.replace(destino, destino.with_name(destino.name + ".1"))
            with open(destino, "a", encoding="utf-8") as f:
                f.write(json.dumps(linea, ensure_ascii=False) + "\n")
    except OSError:
        pass


def alertas(limite: int = 50, solo_no_vistas: bool = True) -> list[dict]:
    salida: list[dict] = []
    base_alertas = casa.carpeta() / "alertas"
    for archivo in (base_alertas / "alertas.jsonl", base_alertas / "alertas.jsonl.1"):
        try:
            lineas = archivo.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for texto in reversed(lineas):
            try:
                fila = json.loads(texto)
            except ValueError:
                continue
            if solo_no_vistas and fila.get("vista"):
                continue
            salida.append(fila)
            if len(salida) >= limite:
                return salida
    return salida


def marcar_alertas_vistas() -> None:
    """Marca como vistas las alertas actuales (reescribe el jsonl activo)."""
    destino = casa.carpeta() / ARCHIVO_ALERTAS
    try:
        lineas = destino.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    nuevas = []
    for texto in lineas:
        try:
            fila = json.loads(texto)
            fila["vista"] = True
            nuevas.append(json.dumps(fila, ensure_ascii=False))
        except ValueError:
            nuevas.append(texto)
    try:
        tmp = destino.with_suffix(".tmp")
        tmp.write_text("\n".join(nuevas) + ("\n" if nuevas else ""), encoding="utf-8")
        os.replace(tmp, destino)
    except OSError:
        pass


def asegurar_recibos(raiz: Path, *, origen: str = "asegurar") -> list[str]:
    """Si el sistema ya es íntegro y falta recibo, lo escribe (backfill)."""
    raiz = Path(raiz).resolve()
    hechos = []
    for m in generar.instalados(raiz):
        carpeta = raiz / base.CARPETA_SISTEMAS_DE_GOBERNANZA / m["id"]
        if not base.integro(base.comprobar_integridad(carpeta)):
            continue
        editor = _editor_de(m)
        if leer_recibo(raiz, editor, m["id"], str(m.get("version") or "")):
            continue
        if escribir_recibo(raiz, carpeta, origen=origen):
            hechos.append(m["id"])
    return hechos


from .nucleo_comprobar import (  # noqa: E402
    _comprobar_sistema,
    _protecciones_desalineadas,
    comprobar,
    mensaje_sistema_alterado,
)
