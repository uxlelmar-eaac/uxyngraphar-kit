"""Publish a governance system from the local catalog to the remote server (CLI and panel)."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import artifact
import catalog
import remote
import specification as spec

base = spec.base


def _load_manifest(system_id: str, root: Path | None = None) -> tuple[Path, dict]:
    folder = catalog.carpeta(system_id, root)
    return folder, base.leer_manifiesto(folder)


def current_publisher(system_id: str, root: Path | None = None) -> str:
    _, manifest = _load_manifest(system_id, root)
    return manifest.get("editor") or artifact.EDITOR_POR_DEFECTO


def set_publisher(system_id: str, publisher: str, root: Path | None = None) -> str:
    """Write `editor` into `sistema.uxyn.json` and return the previous value (or default)."""
    publisher = (publisher or "").strip().lstrip("@")
    if not publisher or not base.ID_VALIDO.match(publisher):
        raise ValueError(f"editor inválido «{publisher}» (kebab-case, p. ej. «ana»; vive en sistema.uxyn.json, campo «editor»)")
    folder, manifest = _load_manifest(system_id, root)
    previous = manifest.get("editor") or artifact.EDITOR_POR_DEFECTO
    if previous == publisher:
        return previous
    manifest["editor"] = publisher
    (folder / base.MANIFIESTO).write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return previous


def _require_no_errors(system_id: str, root: Path | None = None) -> dict:
    row = next((item for item in catalog.listar(root) if item["id"] == system_id), None)
    if row is None:
        raise FileNotFoundError(f"el catálogo no tiene el sistema «{system_id}»")
    if row.get("errores"):
        raise ValueError("el sistema tiene errores:\n" + "\n".join(row["errores"]))
    return row


def session_user() -> str | None:
    """Return the signed-in `@user` slug for the kit session, or None if unavailable."""
    data = remote.sesion()
    user = (data.get("usuario") or "").strip().lstrip("@")
    if user:
        return user
    if not remote.token():
        return None
    try:
        profile = remote.quien_soy()
    except (PermissionError, remote.SinServidor, remote.NoEncontrado):
        return None
    return (profile.get("usuario") or "").strip().lstrip("@") or None


def publish_local(
    system_id: str,
    *,
    dry_run: bool = False,
    align_publisher: bool = False,
    root: Path | None = None,
) -> dict:
    """Package the system and, unless `dry_run` is True, publish it to the marketplace.

    When `align_publisher` is True, updates `editor` in `sistema.uxyn.json` with the active
    session `@user` before packaging. If `editor` is omitted from the manifest and there is an
    active session user, aligns it automatically on publish so `create` -> `publish` chains cleanly.
    """
    _require_no_errors(system_id, root)
    _, manifest = _load_manifest(system_id, root)
    declared_editor = str(manifest.get("editor") or "").strip()
    publisher = declared_editor or artifact.EDITOR_POR_DEFECTO
    aligned = False
    if align_publisher:
        user = session_user()
        if not user:
            raise PermissionError("sin sesión: inicia sesión en Herramienta")
        if publisher != user:
            set_publisher(system_id, user, root)
            publisher = user
            aligned = True
            _require_no_errors(system_id, root)
    elif not declared_editor and not dry_run:
        user = session_user()
        if user and base.ID_VALIDO.match(user):
            set_publisher(system_id, user, root)
            publisher = user
            aligned = True
            _require_no_errors(system_id, root)

    with tempfile.TemporaryDirectory(prefix="uxy-publish-") as tmp:
        archive = artifact.empaquetar(system_id, Path(tmp), root)
        size = archive.stat().st_size
        sha = artifact.sha256_de(archive)
        _, manifest = artifact.leer(archive)
        version = manifest.get("version") or ""
        if dry_run:
            return {
                "simulado": True, "id": system_id, "version": version, "editor": publisher,
                "tamano": size, "sha256": sha, "alineado": aligned,
            }
        result = remote.publicar(archive)
        return {
            **result, "id": result.get("id", system_id), "editor": result.get("editor", publisher),
            "version": result.get("version", version), "alineado": aligned,
            "tamano": size, "sha256": sha,
        }


# 1.x compatibility aliases
esp = spec
editor_actual = current_publisher
fijar_editor = set_publisher
usuario_sesion = session_user


def publicar_local(
    pid: str,
    *,
    simular: bool = False,
    alinear_editor: bool = False,
    raiz: Path | None = None,
) -> dict:
    return publish_local(pid, dry_run=simular, align_publisher=alinear_editor, root=raiz)
