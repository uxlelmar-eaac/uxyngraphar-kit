"""GitHub API backup sync: connection test, file collection, fingerprinting, and single-commit upload."""
from __future__ import annotations

import base64
import hashlib
import json
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

import kit_home as home_mod

from .github_backup import (
    CONFIG_FILE,
    ERROR_COOLDOWN,
    FREQUENCIES,
    GENERAL,
    GitHubError,
    IGNORE_DIRS,
    IGNORE_NAMES_RE,
    LOCK_FILE,
    MANIFEST_FILE,
    MAX_FILE_BYTES,
    PERIODS,
    README_FILE,
    REPO_URL_RE,
    SECRET_RE,
    STATE_FILE,
    CHANGE_DELAY,
    _GitHubClient,
    _explain_error,
    _no_write_msg,
    _read_config,
    _read_state,
    _repo_label,
    _save_state,
    _require_config,
    _target_key,
    repo_from_url,
)


def _no_access_error(client: _GitHubClient, code: int) -> GitHubError:
    """Diagnose a 403/404 response (SSO, classic token missing `repo`, private repo access, or bad URL)."""
    if code == 403 and client.cabeceras.get("x-github-sso"):
        return GitHubError(_explain_error(403, {}, client))
    status, me = client.request("GET", "/user", allow=(401, 403, 404))
    if status == 401:
        return GitHubError(_explain_error(401, {}, client))
    account = str(me.get("login") or "") if status == 200 else ""
    scopes = client.cabeceras.get("x-oauth-scopes")
    if client.token.startswith("ghp_") or (scopes is not None and not client.token.startswith("github_pat_")):
        scope_set = {s.strip() for s in (scopes or "").split(",") if s.strip()}
        if "repo" not in scope_set:
            return GitHubError(
                f"es un token cl\u00e1sico sin el permiso \u00abrepo\u00bb, as\u00ed que no puede ver repositorios privados "
                f"como {_repo_label(client)}: crea uno nuevo con \u00abCrear token en GitHub\u00bb"
            )
    org_hint = (
        f" Si {client.dueno} es una organizaci\u00f3n, el token tiene que crearse con \u00abResource owner\u00bb = {client.dueno} "
        "(y quiz\u00e1 lo tenga que aprobar)."
        if account and account.lower() != client.dueno.lower() else ""
    )
    acct_part = f" (de {account})" if account else ""
    repo_lbl = _repo_label(client)
    return GitHubError(
        f"el token{acct_part} no ve {repo_lbl}: si es privado, en GitHub edita el token y en "
        f"\u00abRepository access\u00bb elige \u00abOnly select repositories\u00bb y marca {repo_lbl}; si no, revisa la URL.{org_hint}"
    )


def _repo_info(client: _GitHubClient) -> dict:
    code, info = client.request("GET", client.ruta, allow=(403, 404))
    if code in (403, 404):
        raise _no_access_error(client, code)
    return info


def _can_write(client: _GitHubClient) -> tuple[bool | None, bool]:
    """Return `(can_write, is_empty_repo)` without leaving visible changes in the repository."""
    code, _ = client.request(
        "POST", f"{client.ruta}/git/blobs",
        {"content": "uxyngraphar: prueba de escritura", "encoding": "utf-8"},
        allow=(403, 404, 409, 422),
    )
    if code in (200, 201):
        return True, False
    if code in (403, 404):
        return False, False
    if code != 409:
        return None, False
    code, _ = client.request(
        "PUT", f"{client.ruta}/contents/{README_FILE}",
        {"message": "uxyngraphar: prueba de escritura"},
        allow=(400, 403, 404, 409, 422),
    )
    return (True if code == 422 else False if code in (403, 404) else None), True


def test_connection(target: str = GENERAL, repo: str | None = None, token: str | None = None) -> dict:
    """Verify repository URL and token read+write access without modifying the repository."""
    prev = {}
    try:
        prev = _require_config(target)
    except ValueError:
        pass
    owner, name = repo_from_url(repo or prev.get("repo") or "")
    token = str(token or "").strip() or prev.get("token")
    if not token:
        raise ValueError("falta el token de GitHub")
    client = _GitHubClient(token, owner, name)
    info = _repo_info(client)
    writable, empty = _can_write(client)
    if writable is False:
        raise GitHubError(_no_write_msg(client))
    is_private = bool(info.get("private"))
    warnings = []
    if not is_private:
        warnings.append("El repositorio es p\u00fablico: cualquiera podr\u00e1 ver tus sistemas.")
    if empty:
        warnings.append("Est\u00e1 vac\u00edo: el primer respaldo crear\u00e1 LEEME-UXYNGRAPHAR.md.")
    if writable is None:
        warnings.append("No se pudo confirmar el permiso de escritura; se sabr\u00e1 en el primer respaldo.")
    return {
        "ok": True, "repo": info.get("full_name") or f"{owner}/{name}", "privado": is_private,
        "rama": info.get("default_branch") or "main", "vacio": empty, "escritura": writable is True,
        "aviso": " ".join(warnings),
    }


def _collect_dir(folder: Path, prefix: str, skipped: list[str]) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for path in sorted(folder.rglob("*")):
        rel = path.relative_to(folder)
        if any(part in IGNORE_DIRS for part in rel.parts) or not path.is_file() or path.is_symlink():
            continue
        dest = f"{prefix}{rel.as_posix()}"
        if IGNORE_NAMES_RE.match(path.name) or path.suffix in (".pyc", ".pyo"):
            skipped.append(dest)
            continue
        out[dest] = path
    return out


def _collect_content(target: str) -> tuple[dict[str, Path], list[str]]:
    """Return `({repo_path: local_path}, skipped_by_name)` for `target`."""
    import catalog as catalogo
    import saved_flows as flujos_guardados

    skipped: list[str] = []
    if target != GENERAL:
        return _collect_dir(catalogo.carpeta(target), "", skipped), skipped
    dedicated = set(_read_config()["sistemas"])
    files: dict[str, Path] = {}
    for sid, (folder, _) in catalogo._sistemas(None).items():
        if sid not in dedicated:
            files.update(_collect_dir(folder, f"sistemas/{sid}/", skipped))
    flows_dir = flujos_guardados._carpeta()
    for path in sorted(flows_dir.glob("*.json")) if flows_dir.is_dir() else []:
        files[f"flujos/{path.name}"] = path
    return files, skipped


def fingerprint(target: str) -> str:
    """Compute a content-change fingerprint (paths, sizes, mtimes) for `cambio` scheduling."""
    files, _ = _collect_content(target)
    digest = hashlib.sha256()
    for rel, path in sorted(files.items()):
        try:
            st = path.stat()
        except OSError:
            continue
        digest.update(f"{rel}\0{st.st_size}\0{st.st_mtime_ns}\n".encode())
    return digest.hexdigest()


def _git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()


def _readme_bytes(target: str) -> bytes:
    if target == GENERAL:
        text = (
            "# Respaldo de uxyngraphar\n\nCopia autom\u00e1tica de tus sistemas de gobernanza (`sistemas/`) y tus flujos "
            "guardados (`flujos/`), hecha por el kit de uxyngraphar.\n\nPara recuperar un sistema, copia su carpeta en "
            "tu cat\u00e1logo local o imp\u00f3rtalo desde el panel (\u00abMis sistemas \u203a Importar\u00bb).\n"
        )
    else:
        text = (
            f"# Respaldo de uxyngraphar: {target}\n\nCopia autom\u00e1tica del sistema de gobernanza \u00ab{target}\u00bb, "
            "hecha por el kit de uxyngraphar. Para recuperarlo, imp\u00f3rtalo desde el panel (\u00abMis sistemas \u203a Importar\u00bb).\n"
        )
    return text.encode()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def run_backup(target: str = GENERAL, reason: str = "manual") -> dict:
    """Upload changed files as a single GitHub commit and persist the backup result."""
    key = _target_key(target)
    now = _now_iso()
    try:
        cfg = _require_config(target)
        current_fp = fingerprint(target)
        result = _upload(target, cfg, reason)
    except (GitHubError, ValueError, FileNotFoundError, OSError) as exc:
        _save_state(key, {"intento": now, "resultado": "error", "error": home_mod.mensaje_de_error(exc)})
        raise
    prev_state = _read_state().get(key) or {}
    _save_state(key, {
        "intento": now, "ultimo_ok": now, "resultado": "sin_cambios" if not result["commit"] else "ok",
        "error": "", "huella": current_fp, "commit": result["commit"] or prev_state.get("commit"),
        "url": result["url"] or prev_state.get("url"), "archivos": result["archivos"], "omitidos": result["omitidos"],
    })
    return result


def _upload(target: str, cfg: dict, reason: str) -> dict:
    owner, name = repo_from_url(cfg["repo"])
    client = _GitHubClient(cfg["token"], owner, name)
    files, skipped = _collect_content(target)
    payloads: dict[str, bytes] = {}
    for rel, path in files.items():
        data = path.read_bytes()
        if len(data) > MAX_FILE_BYTES or SECRET_RE.search(data.decode("utf-8", errors="ignore")):
            skipped.append(rel)
            continue
        payloads[rel] = data
    payloads[README_FILE] = _readme_bytes(target)
    manifest = sorted(payloads)
    payloads[MANIFEST_FILE] = (
        json.dumps({"formato": 1, "origen": "uxyngraphar", "destino": target, "archivos": manifest}, ensure_ascii=False, indent=2) + "\n"
    ).encode()

    info = _repo_info(client)
    default_branch = info.get("default_branch") or "main"
    branch = cfg.get("rama") or default_branch
    code, ref = client.request("GET", f"{client.ruta}/git/ref/heads/{urllib.parse.quote(branch)}", allow=(404, 409))
    if code == 409 or (code == 404 and branch == default_branch and _is_empty_repo(client, default_branch)):
        _initial_commit(client, branch, target)
        code, ref = client.request("GET", f"{client.ruta}/git/ref/heads/{urllib.parse.quote(branch)}")
    new_branch = code == 404
    if new_branch:
        _, ref = client.request("GET", f"{client.ruta}/git/ref/heads/{urllib.parse.quote(default_branch)}")
    base_sha = ref["object"]["sha"]
    _, base_commit = client.request("GET", f"{client.ruta}/git/commits/{base_sha}")
    base_tree = base_commit["tree"]["sha"]
    _, tree = client.request("GET", f"{client.ruta}/git/trees/{base_tree}?recursive=1")
    existing = {e["path"]: e["sha"] for e in tree.get("tree", []) if e.get("type") == "blob"}
    prev_manifest = _previous_manifest(client, existing.get(MANIFEST_FILE))

    entries: list[dict] = []
    for rel, data in sorted(payloads.items()):
        if existing.get(rel) == _git_blob_sha(data):
            continue
        _, blob = client.request(
            "POST", f"{client.ruta}/git/blobs",
            {"content": base64.b64encode(data).decode(), "encoding": "base64"},
        )
        entries.append({"path": rel, "mode": "100644", "type": "blob", "sha": blob["sha"]})
    deleted = [rel for rel in prev_manifest if rel not in payloads and rel in existing]
    entries += [{"path": rel, "mode": "100644", "type": "blob", "sha": None} for rel in deleted]
    result = {
        "commit": None, "url": None, "archivos": len(manifest), "cambiados": 0, "borrados": 0,
        "omitidos": sorted(set(skipped)), "repo": f"{owner}/{name}", "rama": branch,
    }
    if not entries and not new_branch:
        return result
    _, new_tree = client.request("POST", f"{client.ruta}/git/trees", {"base_tree": base_tree, "tree": entries})
    scope_lbl = "general" if target == GENERAL else f"de {target}"
    message = (
        f"uxyngraphar: respaldo {scope_lbl} ({reason}) \u00b7 "
        f"{len(entries) - len(deleted)} cambiado(s), {len(deleted)} borrado(s)"
    )
    _, commit = client.request(
        "POST", f"{client.ruta}/git/commits",
        {"message": message, "tree": new_tree["sha"], "parents": [base_sha]},
    )
    if new_branch:
        client.request("POST", f"{client.ruta}/git/refs", {"ref": f"refs/heads/{branch}", "sha": commit["sha"]})
    else:
        client.request("PATCH", f"{client.ruta}/git/refs/heads/{urllib.parse.quote(branch)}", {"sha": commit["sha"], "force": False})
    return {
        **result, "commit": commit["sha"], "url": f"https://github.com/{owner}/{name}/commit/{commit['sha']}",
        "cambiados": len(entries) - len(deleted), "borrados": len(deleted),
    }


def _is_empty_repo(client: _GitHubClient, branch: str) -> bool:
    code, _ = client.request("GET", f"{client.ruta}/commits?per_page=1", allow=(409, 404))
    return code == 409


def _initial_commit(client: _GitHubClient, branch: str, target: str) -> None:
    client.request(
        "PUT", f"{client.ruta}/contents/{README_FILE}",
        {"message": "uxyngraphar: inicia el respaldo", "branch": branch, "content": base64.b64encode(_readme_bytes(target)).decode()},
    )


def _previous_manifest(client: _GitHubClient, sha: str | None) -> list[str]:
    if not sha:
        return []
    try:
        _, blob = client.request("GET", f"{client.ruta}/git/blobs/{sha}")
        data = json.loads(base64.b64decode(blob.get("content") or ""))
        return [str(x) for x in data.get("archivos", []) if isinstance(x, str)]
    except (ValueError, GitHubError):
        return []


def _iso_seconds(iso: str | None) -> float | None:
    if not iso:
        return None
    try:
        return datetime.fromisoformat(iso).timestamp()
    except ValueError:
        return None


# 1.x compatibility aliases
casa = home_mod
ARCHIVO, ESTADO, CERROJO, MANIFIESTO, LEEME = CONFIG_FILE, STATE_FILE, LOCK_FILE, MANIFEST_FILE, README_FILE
FRECUENCIAS, ESPERA_CAMBIO, ESPERA_TRAS_ERROR, PERIODO = FREQUENCIES, CHANGE_DELAY, ERROR_COOLDOWN, PERIODS
URL_REPO, IGNORAR_NOMBRES, IGNORAR_CARPETAS, SECRETO, MAX_ARCHIVO = REPO_URL_RE, IGNORE_NAMES_RE, IGNORE_DIRS, SECRET_RE, MAX_FILE_BYTES
ErrorGitHub, _Cliente = GitHubError, _GitHubClient
_sin_acceso, _info_repo, _puede_escribir = _no_access_error, _repo_info, _can_write
_archivos_de, _contenido, huella, _sha_git, _leeme, _ahora = _collect_dir, _collect_content, fingerprint, _git_blob_sha, _readme_bytes, _now_iso
_subir, _vacio, _primer_commit, _manifiesto_previo, _segundos = _upload, _is_empty_repo, _initial_commit, _previous_manifest, _iso_seconds


def probar(destino: str = GENERAL, repo: str | None = None, token: str | None = None) -> dict:
    return test_connection(target=destino, repo=repo, token=token)


def respaldar(destino: str = GENERAL, motivo: str = "manual") -> dict:
    return run_backup(target=destino, reason=motivo)
