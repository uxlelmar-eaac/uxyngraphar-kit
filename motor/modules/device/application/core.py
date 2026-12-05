"""Immutable core: external install receipts (`~/.uxyngraphar/recibos/`) and local alerts queue."""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from pathlib import Path

import casa as home_mod
import especificacion as spec
import generar as generate

base = spec.base
RECEIPTS_DIR = "recibos"
ALERTS_DIR = "alertas"
ALERTS_FILE = "alertas/alertas.jsonl"
MAX_ALERTS_BYTES = 1024 * 1024
_lock = threading.Lock()


def _project_hash(root: Path) -> str:
    return hashlib.sha256(str(Path(root).resolve()).encode("utf-8")).hexdigest()[:12]


def receipts_dir(root: Path) -> Path:
    root = Path(root).resolve()
    return home_mod.carpeta() / RECEIPTS_DIR / f"{root.name}-{_project_hash(root)}"


def _safe_name(text: str) -> str:
    return "".join(c if c.isalnum() or c in "-._" else "_" for c in str(text))


def receipt_path(root: Path, editor: str, system_id: str, version: str) -> Path:
    return receipts_dir(root) / f"{_safe_name(editor)}_{_safe_name(system_id)}_{_safe_name(version)}.json"


def _manifest_editor(manifest: dict) -> str:
    ed = manifest.get("editor")
    return ed if isinstance(ed, str) and ed.strip() else "uxyngraphar"


def _integrity_sha(system_dir: Path) -> str | None:
    path = Path(system_dir) / base.INTEGRIDAD
    return base.sha256(path) if path.is_file() else None


def _cached_artifact_sha(editor: str, system_id: str, version: str) -> str | None:
    """Read artifact SHA256 from local remote cache marker without network access."""
    try:
        import remoto

        marker = remoto.cache() / editor / system_id / version / remoto.MARCA_COMPLETO
        if not marker.is_file():
            return None
        data = json.loads(marker.read_text(encoding="utf-8"))
        sha = data.get("sha256")
        return sha if isinstance(sha, str) and sha else None
    except (OSError, ValueError, AttributeError, ImportError):
        return None


def _index_sha(editor: str, system_id: str, version: str) -> str | None:
    """Compare against cached remote index without raising on offline errors."""
    try:
        import remoto

        try:
            data = remoto.indice(refrescar=False)
        except remoto.SinServidor:
            return None
        for item in data.get("sistemas") or []:
            if item.get("id") != system_id or item.get("editor", "uxyngraphar") != editor:
                continue
            for ver in item.get("versiones") or []:
                if ver.get("version") == version and isinstance(ver.get("sha256"), str):
                    return ver["sha256"] or None
    except Exception:  # noqa: BLE001
        return None
    return None


def write_receipt(
    root: Path,
    system_dir: Path | None = None,
    *,
    system_id: str | None = None,
    origin: str = "motor",
    artifact_sha256: str | None = None,
) -> Path | None:
    """Persist external integrity receipt after install/update. Swallows disk errors."""
    root = Path(root).resolve()
    folder = Path(system_dir) if system_dir else None
    if folder is None and system_id:
        folder = root / base.CARPETA_SISTEMAS_DE_GOBERNANZA / system_id
    if folder is None or not base.tiene_manifiesto(folder):
        return None
    manifest = base.leer_manifiesto(folder)
    editor = _manifest_editor(manifest)
    version = str(manifest.get("version") or "")
    sha_int = _integrity_sha(folder)
    if not sha_int:
        return None
    if artifact_sha256 is None:
        artifact_sha256 = _cached_artifact_sha(editor, manifest["id"], version)
    receipt = {
        "formato": 1, "editor": editor, "id": manifest["id"], "version": version,
        "sha256": artifact_sha256, "sha256_integridad": sha_int,
        "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "origen": origin, "proyecto": str(root),
    }
    dest = receipt_path(root, editor, manifest["id"], version)
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(".tmp")
        tmp.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, dest)
        return dest
    except OSError:
        return None


def read_receipt(root: Path, editor: str, system_id: str, version: str) -> dict | None:
    path = receipt_path(root, editor, system_id, version)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def record_alert(kind: str, message: str, *, project: str = "", system: str = "", **extra) -> None:
    """Append an alert to the local alerts JSONL queue without failing the caller."""
    entry = {
        "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "tipo": kind, "mensaje": message,
        "proyecto": project, "sistema": system, "vista": False, **extra,
    }
    if not home_mod.carpeta().is_dir() and not os.environ.get("UXYNGRAPHAR_HOME"):
        return
    try:
        with _lock:
            home_mod.carpeta().mkdir(parents=True, exist_ok=True)
            dest = home_mod.carpeta() / ALERTS_FILE
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.is_file() and dest.stat().st_size > MAX_ALERTS_BYTES:
                os.replace(dest, dest.with_name(dest.name + ".1"))
            with open(dest, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass


def list_alerts(limit: int = 50, unread_only: bool = True) -> list[dict]:
    out: list[dict] = []
    alerts_dir = home_mod.carpeta() / ALERTS_DIR
    for path in (alerts_dir / "alertas.jsonl", alerts_dir / "alertas.jsonl.1"):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for raw in reversed(lines):
            try:
                row = json.loads(raw)
            except ValueError:
                continue
            if unread_only and row.get("vista"):
                continue
            out.append(row)
            if len(out) >= limit:
                return out
    return out


def mark_alerts_seen() -> None:
    """Mark all entries in the active alerts JSONL file as seen."""
    dest = home_mod.carpeta() / ALERTS_FILE
    try:
        lines = dest.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    updated = []
    for raw in lines:
        try:
            row = json.loads(raw)
            row["vista"] = True
            updated.append(json.dumps(row, ensure_ascii=False))
        except ValueError:
            updated.append(raw)
    try:
        tmp = dest.with_suffix(".tmp")
        tmp.write_text("\n".join(updated) + ("\n" if updated else ""), encoding="utf-8")
        os.replace(tmp, dest)
    except OSError:
        pass


def ensure_receipts(root: Path, *, origin: str = "asegurar") -> list[str]:
    """Backfill external receipts for intact installed systems that lack one."""
    root = Path(root).resolve()
    done = []
    for item in generate.instalados(root):
        folder = root / base.CARPETA_SISTEMAS_DE_GOBERNANZA / item["id"]
        if not base.integro(base.comprobar_integridad(folder)):
            continue
        editor = _manifest_editor(item)
        if read_receipt(root, editor, item["id"], str(item.get("version") or "")):
            continue
        if write_receipt(root, folder, origin=origin):
            done.append(item["id"])
    return done


# 1.x compatibility aliases (defined before core_check import)
casa, esp, generar = home_mod, spec, generate
CARPETA_RECIBOS, CARPETA_ALERTAS, ARCHIVO_ALERTAS, MAX_ALERTAS_BYTES = RECEIPTS_DIR, ALERTS_DIR, ALERTS_FILE, MAX_ALERTS_BYTES
_huella_proyecto, carpeta_recibos, _seguro_nombre, ruta_recibo = _project_hash, receipts_dir, _safe_name, receipt_path
_editor_de, _sha_integridad, _sha_artefacto_cache, _sha_indice = _manifest_editor, _integrity_sha, _cached_artifact_sha, _index_sha
leer_recibo, marcar_alertas_vistas = read_receipt, mark_alerts_seen


def escribir_recibo(raiz: Path, sistema: Path | None = None, *, pid: str | None = None,
                    origen: str = "motor", sha256_artefacto: str | None = None) -> Path | None:
    return write_receipt(raiz, sistema, system_id=pid, origin=origen, artifact_sha256=sha256_artefacto)


def registrar_alerta(tipo: str, mensaje: str, *, proyecto: str = "", sistema: str = "", **extra) -> None:
    record_alert(tipo, mensaje, project=proyecto, system=sistema, **extra)


def alertas(limite: int = 50, solo_no_vistas: bool = True) -> list[dict]:
    return list_alerts(limit=limite, unread_only=solo_no_vistas)


def asegurar_recibos(raiz: Path, *, origen: str = "asegurar") -> list[str]:
    return ensure_receipts(raiz, origin=origen)


from .core_check import (  # noqa: E402, F401
    _comprobar_sistema, _protecciones_desalineadas, altered_system_message, check, comprobar, mensaje_sistema_alterado,
)
