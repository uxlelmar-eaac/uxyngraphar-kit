"""Creator: applies the catalog engine to standalone drafts and synchronizes with the web Creator.

Two roles:
- Server bridge (ADR 0013): backend invokes `uxyngraphar creator validate|new|from-spec|pack --dir D --json`.
- Local <-> web sync (`creator drafts|pull|push`): tracks server `revision` and raises `SyncConflict`
  on concurrent edits so nothing is overwritten silently.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import shutil
import tempfile
from pathlib import Path

import artifact
import catalog
import generator
import kit_home
import remote
import specification as spec

base = spec.base
STATE_FILE = "creador.json"
RESERVED_PREFIXES = ("scripts/uxyn/",)
MAX_FILES = 400
MAX_FILE_BYTES = 256 * 1024
MAX_TOTAL_BYTES = 5 * 1024 * 1024
MAX_DIFF_LINES = 400


class SyncConflict(RuntimeError):
    """Both web and local modified the same draft since the last synchronization."""

    def __init__(self, slug: str, web_revision: int, diffs: list[dict]):
        super().__init__(
            f"«{slug}» cambió en la web (revisión {web_revision}) y en este equipo: elige qué conservar con --conservar web|local"
        )
        self.slug, self.revision_web, self.diferencias = slug, web_revision, diffs


def is_reserved(rel_path: str) -> bool:
    return rel_path == base.INTEGRIDAD or rel_path.startswith(RESERVED_PREFIXES) or bool(base.IGNORAR.search(rel_path))


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# Server bridge: single system inside a directory

def _single_system_id(folder: Path) -> str:
    ids = list(catalog._systems(folder))
    if len(ids) != 1:
        raise ValueError(f"{folder}: debe contener exactamente un sistema (hay {len(ids)})")
    return ids[0]


def validate_dir(folder: Path) -> dict:
    """Return errors, warnings, pending work, and implemented status for the single system in `folder`."""
    folder = Path(folder)
    system_id = _single_system_id(folder)
    manifest = catalog.list_systems(folder)[0]
    pending = generator.pendientes(system_id, folder)
    import implemented
    imp = implemented.evaluate(catalog.system_dir(system_id, folder))
    return {
        "id": system_id, "version": manifest.get("version", ""), "titulo": manifest.get("titulo", ""),
        "valido": not manifest["errores"], "listo": pending["listo"], "errores": manifest["errores"],
        "avisos": manifest.get("avisos", []), "marcadores": pending["marcadores"],
        "faltan_recomendadas": pending["faltan_recomendadas"], "siguiente": pending["siguiente"], "implementado": imp,
    }


def read_text_map(folder: Path, system_id: str) -> dict[str, str]:
    """Return `{rel_path: utf8_text}` for non-reserved text files of `system_id`."""
    sys_dir = catalog.system_dir(system_id, folder)
    files = {}
    for rel_path in base.archivos_del_sistema(sys_dir):
        if is_reserved(rel_path):
            continue
        text = _read_utf8(sys_dir / rel_path)
        if text is not None:
            files[rel_path] = text
    return files


def list_binaries(folder: Path, system_id: str) -> list[str]:
    """Return non-UTF-8 files kept locally that are not uploaded to web drafts."""
    sys_dir = catalog.system_dir(system_id, folder)
    return [rel for rel in base.archivos_del_sistema(sys_dir) if not is_reserved(rel) and _read_utf8(sys_dir / rel) is None]


def _read_utf8(path: Path) -> str | None:
    data = path.read_bytes()
    if b"\x00" in data:
        return None
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return text.replace("\r\n", "\n").replace("\r", "\n")


def write_files(folder: Path, system_id: str, files: dict[str, str]) -> Path:
    """Write `files` into `folder/<system_id>/`, preserving `scripts/uxyn/` and local-only binaries."""
    if not base.ID_VALIDO.match(system_id):
        raise ValueError(f"id inválido «{system_id}»")
    if len(files) > MAX_FILES:
        raise ValueError(f"demasiados archivos (máximo {MAX_FILES})")
    destination = (Path(folder) / system_id).resolve()
    for rel_path in files:
        _validate_rel_path(rel_path)
    if destination.exists():
        for path in sorted(destination.rglob("*"), reverse=True):
            rel_path = path.relative_to(destination).as_posix()
            if path.is_file() and not rel_path.startswith(RESERVED_PREFIXES) and rel_path not in files and _read_utf8(path) is None:
                continue
            if path.is_file() and not rel_path.startswith(RESERVED_PREFIXES):
                path.unlink()
            elif path.is_dir() and not any(path.iterdir()):
                path.rmdir()
    for rel_path, content in files.items():
        target = destination / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return destination


def _validate_rel_path(rel_path: str) -> None:
    parts = rel_path.split("/")
    if (
        not rel_path or not rel_path.isascii() or " " in rel_path or "\\" in rel_path or ":" in rel_path
        or rel_path.startswith("/") or any(part in ("", ".", "..") for part in parts) or is_reserved(rel_path)
    ):
        raise ValueError(f"ruta no aceptada: {rel_path!r}")


def create_draft(folder: Path, system_id: str, title: str, family: str = "proceso", description: str = "") -> dict:
    """Create a starter system from `_base` inside `folder` and return its text files."""
    catalog.create_system(system_id, title, description, root=Path(folder), family=family)
    return {"id": system_id, "archivos": read_text_map(Path(folder), system_id)}


def create_from_spec(folder: Path, spec_data: dict) -> dict:
    """Generate a full system from a JSON spec inside `folder`."""
    result = generator.desde_spec(spec_data, aplicar=True, raiz=Path(folder))
    if result["errores"]:
        return {"errores": result["errores"], "avisos": result.get("avisos", [])}
    return {"id": result["id"], "errores": [], "avisos": result.get("avisos", []), "archivos": read_text_map(Path(folder), result["id"])}


def pack_dir(folder: Path, destination: Path) -> dict:
    """Build and package the single system in `folder` into a publishable zip."""
    system_id = _single_system_id(Path(folder))
    archive = artifact.pack_system(system_id, Path(destination), Path(folder))
    return {"id": system_id, "zip": str(archive), "sha256": artifact.sha256_of(archive), "tamano": archive.stat().st_size}


# Web Creator sync

def _load_state() -> dict:
    data = kit_home.leer_json(STATE_FILE, {})
    return data if isinstance(data, dict) else {}


def _save_state(slug: str, revision: int, files: dict[str, str]) -> None:
    state = _load_state()
    by_server = state.setdefault(remote.servidor() or "", {})
    by_server[slug] = {"revision": revision, "huellas": {rel: content_hash(txt) for rel, txt in files.items()}}
    kit_home.escribir_json(STATE_FILE, state)


def _remembered(slug: str) -> dict:
    return _load_state().get(remote.servidor() or "", {}).get(slug) or {}


def compute_diffs(before: dict[str, str], after: dict[str, str]) -> list[dict]:
    """Compute per-file change type and truncated unified diff between two snapshots."""
    diffs = []
    for rel_path in sorted(set(before) | set(after)):
        old_text, new_text = before.get(rel_path), after.get(rel_path)
        if old_text == new_text:
            continue
        lines = list(difflib.unified_diff((old_text or "").splitlines(), (new_text or "").splitlines(), f"web/{rel_path}", f"local/{rel_path}", lineterm=""))
        diffs.append({"ruta": rel_path, "cambio": "nuevo" if old_text is None else "borrado" if new_text is None else "cambiado", "diff": "\n".join(lines[:MAX_DIFF_LINES])})
    return diffs


def _local_dir(slug: str, cat: Path | None = None) -> Path:
    return catalog.catalog_dir(cat) / slug


def _local_files(slug: str, cat: Path | None = None) -> dict[str, str]:
    return read_text_map(catalog.catalog_dir(cat), slug) if base.tiene_manifiesto(_local_dir(slug, cat)) else {}


def _changed_locally(slug: str, local_files: dict[str, str]) -> bool:
    digests = _remembered(slug).get("huellas")
    if digests is None:
        return bool(local_files)
    return {rel: content_hash(txt) for rel, txt in local_files.items()} != digests


def list_drafts(cat: Path | None = None) -> list[dict]:
    """Return remote web Creator drafts annotated with local presence and synced revision."""
    status_code, body = remote._pedir_json("/me/creador/borradores", metodo="GET", con_sesion=True)
    _raise_for_status(status_code, body)
    rows = body.get("borradores", []) if isinstance(body, dict) else []
    for row in rows:
        remembered = _remembered(row.get("slug", ""))
        row["en_equipo"] = base.tiene_manifiesto(_local_dir(row.get("slug", ""), cat))
        row["revision_equipo"] = remembered.get("revision")
    return rows


def _raise_for_status(status_code: int, body: dict) -> None:
    if status_code == 401:
        raise PermissionError(remote._mensaje(body, "sin sesión o caducada: uxyngraphar iniciar-sesion"))
    if status_code == 404:
        raise remote.NoEncontrado(remote._mensaje(body, "ese borrador no existe en tu cuenta"))
    if status_code >= 400 and status_code != 409:
        raise remote.SinServidor(remote._mensaje(body, f"el servidor respondió HTTP {status_code}"))


def _extract_revision(body: object) -> int:
    """Extract draft revision from top-level response (200) or `details` (409 conflict payload)."""
    if not isinstance(body, dict):
        return 0
    details = body.get("details")
    for source in (details if isinstance(details, dict) else {}, body):
        value = source.get("revision")
        if isinstance(value, int) and not isinstance(value, bool) and value > 0:
            return value
    return 0


def _fetch_web_draft(slug: str) -> tuple[int, dict[str, str]]:
    status_code, body = remote._pedir_json(f"/me/creador/borradores/{slug}", metodo="GET", con_sesion=True)
    _raise_for_status(status_code, body)
    files = {
        item["ruta"]: item["contenido"]
        for item in body.get("archivos", [])
        if isinstance(item, dict) and isinstance(item.get("ruta"), str) and isinstance(item.get("contenido"), str)
    }
    return int(body.get("revision") or 0), files


def pull_draft(slug: str, keep: str | None = None, cat: Path | None = None) -> dict:
    """Pull remote draft `slug` into the local catalog, raising `SyncConflict` if both sides changed."""
    if not base.ID_VALIDO.match(slug):
        raise ValueError(f"borrador inválido «{slug}»")
    revision, web_files = _fetch_web_draft(slug)
    local_files = _local_files(slug, cat)
    remembered_rev = _remembered(slug).get("revision")
    if local_files == web_files:
        _save_state(slug, revision, web_files)
        return {"slug": slug, "revision": revision, "accion": "al_dia", "ruta": str(_local_dir(slug, cat))}
    if _changed_locally(slug, local_files) and local_files and keep != "web":
        if keep == "local":
            _save_state(slug, revision, local_files)
            return {"slug": slug, "revision": revision, "accion": "conservado_local", "ruta": str(_local_dir(slug, cat))}
        raise SyncConflict(slug, revision, compute_diffs(web_files, local_files))
    write_files(catalog.catalog_dir(cat), slug, web_files)
    _save_state(slug, revision, web_files)
    return {
        "slug": slug, "revision": revision, "accion": "bajado" if remembered_rev is not None or local_files else "nuevo",
        "ruta": str(_local_dir(slug, cat)), "archivos": len(web_files),
    }


def push_draft(slug: str, keep: str | None = None, cat: Path | None = None) -> dict:
    """Push local catalog system `slug` to its remote web draft (creating it if needed)."""
    local_files = _local_files(slug, cat)
    if not local_files:
        raise FileNotFoundError(f"el catálogo local no tiene el sistema «{slug}»")
    total_bytes = sum(len(txt.encode("utf-8")) for txt in local_files.values())
    if total_bytes > MAX_TOTAL_BYTES or any(len(txt.encode("utf-8")) > MAX_FILE_BYTES for txt in local_files.values()):
        raise ValueError(
            f"«{slug}» es demasiado grande para el Creador web (máximo {MAX_FILE_BYTES // 1024} KB "
            f"por archivo y {MAX_TOTAL_BYTES // (1024 * 1024)} MB en total)"
        )
    base_rev = _remembered(slug).get("revision") or 0
    payload = {"revision": base_rev, "archivos": [{"ruta": r, "contenido": t} for r, t in sorted(local_files.items())]}
    status_code, response = remote._pedir_json(f"/me/creador/borradores/{slug}", payload, metodo="PUT", con_sesion=True)
    if status_code == 409:
        revision = _extract_revision(response)
        if keep == "local" and revision:
            payload["revision"] = revision
            status_code, response = remote._pedir_json(f"/me/creador/borradores/{slug}", payload, metodo="PUT", con_sesion=True)
        elif keep == "web":
            return pull_draft(slug, keep="web", cat=cat)
        if status_code == 409:
            revision, web_files = _fetch_web_draft(slug)
            raise SyncConflict(slug, revision, compute_diffs(web_files, local_files))
    _raise_for_status(status_code, response)
    revision = _extract_revision(response)
    if not revision:
        raise remote.SinServidor("el servidor no confirmó la revisión del borrador: no se ha dado por subido")
    _save_state(slug, revision, local_files)
    return {"slug": slug, "revision": revision, "accion": "subido", "archivos": len(local_files), "solo_en_equipo": list_binaries(catalog.catalog_dir(cat), slug)}


def with_temp_dir(func, *args):
    """Run `func(temp_dir, *args)` and clean up the temporary directory afterwards."""
    tmp_dir = Path(tempfile.mkdtemp(prefix="uxy-creator-"))
    try:
        return func(tmp_dir, *args)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def parse_input_json(text: str) -> dict:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON inválido: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("se esperaba un objeto JSON")
    return data


# 1.x compatibility aliases
artefacto, casa, catalogo, esp, generador, remoto = artifact, kit_home, catalog, spec, generator, remote
ARCHIVO_ESTADO, RESERVADOS, MAX_ARCHIVOS = STATE_FILE, RESERVED_PREFIXES, MAX_FILES
MAX_BYTES_ARCHIVO, MAX_BYTES_TOTAL, MAX_LINEAS_DIFERENCIA = MAX_FILE_BYTES, MAX_TOTAL_BYTES, MAX_DIFF_LINES
Conflicto = SyncConflict
reservado, huella, validar, leer, binarios, escribir = is_reserved, content_hash, validate_dir, read_text_map, list_binaries, write_files
desde_spec, empaquetar, diferencias, borradores = create_from_spec, pack_dir, compute_diffs, list_drafts
con_carpeta_temporal, json_de_entrada = with_temp_dir, parse_input_json
_estado, _guardar_estado, _recordado, _web = _load_state, _save_state, _remembered, _fetch_web_draft


def nuevo(carpeta: Path, pid: str, titulo: str, familia: str = "proceso", descripcion: str = "") -> dict:
    return create_draft(carpeta, pid, titulo, family=familia, description=descripcion)


def bajar(slug: str, conservar: str | None = None, cat: Path | None = None) -> dict:
    return pull_draft(slug, keep=conservar, cat=cat)


def subir(slug: str, conservar: str | None = None, cat: Path | None = None) -> dict:
    return push_draft(slug, keep=conservar, cat=cat)
