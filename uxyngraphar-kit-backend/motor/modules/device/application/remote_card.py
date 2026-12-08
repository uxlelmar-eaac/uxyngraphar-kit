"""Remote governance system cards, cache download, user library, and device session auth."""
from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import artefacto as artifact_mod
import kit_home as home_mod
import specification as spec

base = spec.base

# Controlled circular import: `remote.py` imports this submodule at the bottom after defining these.
from .remote import (  # noqa: E402
    CACHE_DIR_NAME,
    COMPLETE_MARKER,
    DEFAULT_SERVER,
    FAIL_COOLDOWN,
    INDEX_FILE,
    INDEX_TIMEOUT,
    INDEX_TTL,
    LIBRARY_FILE,
    NET_TIMEOUT,
    NoServer,
    NotFound,
    REF_RE,
    SESSION_FILE,
    SESSION_PREFIX,
    _live,
)

# Live lookups: patches on the canonical module (or its 1.x facade) are observed here.
server_url = _live("servidor")
cache_dir = _live("cache")
_request = _live("_pedir")
_fetch_json = _live("_json")
fetch_index = _live("indice")
resolve_ref = _live("resolver")


def system_card(ref: str) -> dict:
    resolved = resolve_ref(ref)
    try:
        return {**_fetch_json(f"/sistemas/{resolved['editor']}/{resolved['id']}"), "resuelta": resolved}
    except NoServer:
        entry = next(s for s in fetch_index()["sistemas"] if s["id"] == resolved["id"] and s["editor"] == resolved["editor"])
        return {**entry, "resuelta": resolved}


def cached_path(publisher: str, sid: str, version: str) -> Path | None:
    folder = cache_dir() / publisher / sid / version
    return folder / sid if (folder / COMPLETE_MARKER).is_file() and (folder / sid).is_dir() else None


def fetch_system(ref: str) -> Path:
    """Download, verify sha256, unpack, and cache `<cache>/<editor>/<id>/<version>/<id>/`."""
    resolved = resolve_ref(ref)
    cached = cached_path(resolved["editor"], resolved["id"], resolved["version"])
    if cached and base.integro(base.comprobar_integridad(cached)):
        return cached
    dest = cache_dir() / resolved["editor"] / resolved["id"] / resolved["version"]
    if dest.exists():
        import repo
        repo.borrar_arbol(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".descargando-") as tmp:
        zip_path = Path(tmp) / artifact_mod.nombre(resolved["id"], resolved["version"])
        url_path = f"/sistemas/{resolved['editor']}/{resolved['id']}/versiones/{resolved['version']}/descarga"
        with _request(url_path, cabeceras={"Accept": "application/zip", **_auth_headers()}) as resp, open(zip_path, "wb") as handle:
            shutil.copyfileobj(resp, handle)
        digest = artifact_mod.sha256_de(zip_path)
        if resolved.get("sha256") and digest != resolved["sha256"]:
            raise artifact_mod.ArtefactoInvalido(
                f"{resolved['id']}@{resolved['version']}: sha256 distinto al del \u00edndice ({digest} \u2260 {resolved['sha256']})"
            )
        sid, manifest = artifact_mod.leer(zip_path)
        if sid != resolved["id"] or manifest.get("version") != resolved["version"]:
            raise artifact_mod.ArtefactoInvalido(
                f"el artefacto trae {sid}@{manifest.get('version')} y se pidi\u00f3 {resolved['id']}@{resolved['version']}"
            )
        unpacked = artifact_mod.desempaquetar(zip_path, Path(tmp) / "x")
        staged = Path(tmp) / "final"
        staged.mkdir()
        unpacked.rename(staged / sid)
        (staged / COMPLETE_MARKER).write_text(json.dumps({"sha256": digest, "editor": resolved["editor"]}) + "\n", encoding="utf-8")
        staged.rename(dest)
    import repo
    repo.solo_lectura(dest / resolved["id"])
    return dest / resolved["id"]


def _saved_library() -> dict:
    try:
        data = json.loads((cache_dir() / LIBRARY_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict) or not isinstance(data.get("sistemas"), list):
        return {}
    try:
        current = server_url()
    except NoServer:
        current = None
    return data if not current or data.get("_servidor") in (None, current) else {}


def _library_systems() -> list[dict]:
    """Convert cached library entries into index-shaped dicts without using the network."""
    out = []
    for item in _saved_library().get("sistemas", []):
        if not isinstance(item, dict) or not REF_RE.match(f"{item.get('editor')}/{item.get('id')}"):
            continue
        versions = (
            [{"version": item["version"], "sha256": item.get("sha256") or "", "tamano": item.get("tamano") or 0,
              "motor": item.get("motor") or ">=0.0", "retirada": False}]
            if item.get("version") else []
        )
        out.append({
            "editor": item["editor"], "id": item["id"], "titulo": item.get("titulo", ""), "versiones": versions,
            "origen": item.get("origen"), "de_pago": bool(item.get("de_pago")), "privado": bool(item.get("privado")),
        })
    return out


def _with_library(public_items: list[dict]) -> list[dict]:
    """Merge public index items with private/paid library items not listed publicly."""
    seen = {(s.get("editor"), s.get("id")) for s in public_items}
    return [*public_items, *(s for s in _library_systems() if (s["editor"], s["id"]) not in seen)]


def fetch_library(refresh: bool = True) -> dict:
    """Fetch `/me/biblioteca` with session auth (304 on ETag match; falls back to cache offline)."""
    saved = _saved_library()
    if not refresh and saved:
        return saved
    if not auth_token():
        raise PermissionError("sin sesi\u00f3n: uxyngraphar iniciar-sesion")
    headers = {**_auth_headers()}
    if saved.get("_etag") and saved.get("_servidor") == server_url():
        headers["If-None-Match"] = saved["_etag"]
    try:
        with _request("/me/biblioteca", cabeceras=headers) as resp:
            if getattr(resp, "code", 200) == 304:
                data = saved
            else:
                data = json.loads(resp.read().decode("utf-8"))
                if not isinstance(data, dict) or not isinstance(data.get("sistemas"), list):
                    raise NoServer("el servidor devolvi\u00f3 una biblioteca inv\u00e1lida")
                data["_etag"] = resp.headers.get("ETag", "")
    except NoServer:
        if saved:
            return saved
        raise
    data.update(_recibido=time.time(), _servidor=server_url(), _usuario=session_info().get("usuario"))
    cache_dir().mkdir(parents=True, exist_ok=True)
    (cache_dir() / LIBRARY_FILE).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def forget_library() -> bool:
    path = cache_dir() / LIBRARY_FILE
    if path.is_file():
        path.unlink()
        return True
    return False


def sync_library(notify=None) -> dict:
    """Download all compatible library systems into the local cache without modifying repos."""
    data = fetch_library(refresh=True)
    out = {"total": 0, "descargados": [], "al_dia": [], "omitidos": [], "fallidos": []}
    for item in data.get("sistemas", []):
        if not isinstance(item, dict):
            continue
        ref = f"{item.get('editor')}/{item.get('id')}"
        out["total"] += 1
        if not item.get("version") or not item.get("sha256"):
            out["omitidos"].append({"ref": ref, "motivo": "sin versi\u00f3n publicada"})
            continue
        if not spec.motor_compatible(item.get("motor") or ">=0.0"):
            out["omitidos"].append({"ref": ref, "motivo": f"requiere motor {item['motor']}"})
            continue
        if cached_path(item["editor"], item["id"], item["version"]):
            out["al_dia"].append(ref)
            continue
        try:
            fetch_system(f"{ref}@{item['version']}")
            out["descargados"].append(f"{ref}@{item['version']}")
            if notify:
                notify(f"{ref}@{item['version']}")
        except (NoServer, NotFound, PermissionError, artifact_mod.ArtefactoInvalido, OSError, ValueError) as exc:
            out["fallidos"].append({"ref": ref, "error": str(exc)})
    return out


def clear_cache() -> int:
    """Delete cached remote systems and saved index; return count of cached versions removed."""
    folder = cache_dir()
    if not folder.is_dir():
        return 0
    count = len(list(folder.glob(f"*/*/*/{COMPLETE_MARKER}")))
    import repo
    repo.borrar_arbol(folder)
    return count


class SessionRejected(PermissionError):
    """Raised when the user rejects the device code or it expires before approval."""


def session_info() -> dict:
    data = home_mod.leer_json(SESSION_FILE, {})
    if not isinstance(data, dict) or not data.get("token"):
        return {}
    data.setdefault("tipo", "sesion" if str(data["token"]).startswith(SESSION_PREFIX) else "publicacion")
    return data


def auth_token() -> str | None:
    if os.environ.get("UXYNGRAPHAR_TOKEN"):
        return os.environ["UXYNGRAPHAR_TOKEN"]
    data = session_info()
    if not data:
        return None
    try:
        current = server_url()
    except NoServer:
        current = None
    if data.get("servidor") and current and data["servidor"] != current:
        return None
    return data.get("token")


def _auth_headers() -> dict:
    tok = auth_token()
    return {"Authorization": f"Bearer {tok}"} if tok else {}


def save_token(value: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9._~+/=-]{16,512}", value or ""):
        raise ValueError("token de publicaci\u00f3n con formato inv\u00e1lido")
    kind = "sesion" if value.startswith(SESSION_PREFIX) else "publicacion"
    return home_mod.escribir_json(SESSION_FILE, {"tipo": kind, "token": value, "servidor": server_url()}, privado=True)


def delete_token() -> bool:
    path = home_mod.carpeta() / SESSION_FILE
    if path.is_file():
        path.unlink()
        return True
    return False


def _request_json(path: str, body: dict | None = None, method: str = "POST", with_session: bool = False,
                  timeout: float = NET_TIMEOUT) -> tuple[int, dict]:
    """Like `_request`, returning (HTTP status, JSON dict) even on 4xx for device auth polling."""
    headers = {"Content-Type": "application/json", **(_auth_headers() if with_session else {})}
    payload = json.dumps(body or {}).encode() if method in ("POST", "PUT", "PATCH") else None
    url = server_url()
    if not url:
        raise NoServer("sin red (UXYNGRAPHAR_SIN_RED)")
    req = urllib.request.Request(  # noqa: S310 - configured https server
        url + path, data=payload, method=method,
        headers={"User-Agent": f"uxyngraphar/{spec.VERSION_MOTOR}", "Accept": "application/json", **headers},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - configured https server
            text = resp.read().decode("utf-8")
            return resp.status, (json.loads(text) if text.strip() else {})
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read().decode("utf-8") or "{}")
        except (ValueError, OSError):
            return exc.code, {}
        finally:
            exc.close()
    except (urllib.error.URLError, OSError) as exc:
        raise NoServer(f"{url}: no responde ({getattr(exc, 'reason', exc)})") from None


def _error_message(body: dict, default: str) -> str:
    msg = body.get("message") or body.get("error") or default
    return "; ".join(msg) if isinstance(msg, list) else str(msg)


def device_name() -> str:
    import platform
    import socket
    host = socket.gethostname().split(".")[0] or "equipo"
    return f"{host} ({platform.system() or 'sistema'})"[:80]


def request_device_code(device: str | None = None) -> dict:
    """Step 1 of device login: request `{codigo_dispositivo, codigo_usuario, url, ...}`."""
    code, body = _request_json("/dispositivo/codigo", {"equipo": device or device_name()})
    if code not in {200, 201}:
        raise NoServer(_error_message(body, f"no se pudo iniciar sesi\u00f3n (HTTP {code})"))
    if not body.get("codigo_dispositivo") or not body.get("codigo_usuario"):
        raise NoServer("el servidor devolvi\u00f3 una respuesta inesperada")
    return body


# 1.x compatibility aliases
artefacto, casa, esp = artifact_mod, home_mod, spec
SERVIDOR_POR_DEFECTO, CARPETA_CACHE, ARCHIVO_INDICE = DEFAULT_SERVER, CACHE_DIR_NAME, INDEX_FILE
ARCHIVO_BIBLIOTECA, ARCHIVO_SESION, VIGENCIA_INDICE = LIBRARY_FILE, SESSION_FILE, INDEX_TTL
SEGUNDOS_RED, SEGUNDOS_INDICE, PAUSA_TRAS_FALLO = NET_TIMEOUT, INDEX_TIMEOUT, FAIL_COOLDOWN
MARCA_COMPLETO, REFERENCIA, PREFIJO_SESION = COMPLETE_MARKER, REF_RE, SESSION_PREFIX
SinServidor, NoEncontrado, SesionRechazada = NoServer, NotFound, SessionRejected
servidor, cache, _pedir, _json, indice, resolver = server_url, cache_dir, _request, _fetch_json, fetch_index, resolve_ref
ficha, en_cache, traer = system_card, cached_path, fetch_system
_biblioteca_guardada, _sistemas_biblioteca, _con_biblioteca = _saved_library, _library_systems, _with_library
olvidar_biblioteca, limpiar_cache = forget_library, clear_cache
sesion, token, _autorizacion, guardar_token, borrar_token = session_info, auth_token, _auth_headers, save_token, delete_token
_mensaje, nombre_equipo = _error_message, device_name


def biblioteca(refrescar: bool = True) -> dict:
    return fetch_library(refresh=refrescar)


def sincronizar(avisar=None) -> dict:
    return sync_library(notify=avisar)


def _pedir_json(ruta: str, cuerpo: dict | None = None, metodo: str = "POST", con_sesion: bool = False,
                segundos: float = NET_TIMEOUT) -> tuple[int, dict]:
    return _request_json(ruta, body=cuerpo, method=metodo, with_session=con_sesion, timeout=segundos)


def pedir_codigo(equipo: str | None = None) -> dict:
    return request_device_code(device=equipo)
