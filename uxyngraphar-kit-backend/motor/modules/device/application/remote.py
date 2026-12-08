"""Remote governance systems server client (`/v1/sistemas`): index, search, fetch, and publish.

Server resolution: `UXYNGRAPHAR_SERVIDOR` env -> `casa.json["servidor"]` -> DEFAULT_SERVER.
`UXYNGRAPHAR_SIN_RED=1` disables network access so tests and offline devices use local cache only.
"""
from __future__ import annotations

import contextlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import artefacto as artifact
import kit_home as home_mod
import specification as spec

base = spec.base
DEFAULT_SERVER = "https://api.uxyngraphar.com/v1"
CACHE_DIR_NAME = "sistemas-de-gobernanza"
INDEX_FILE = "indice.json"
LIBRARY_FILE = "biblioteca.json"
SESSION_FILE = "sesion.json"
INDEX_TTL = 600
NET_TIMEOUT = 15
INDEX_TIMEOUT = 5
FAIL_COOLDOWN = 60
COMPLETE_MARKER = ".completo"
SESSION_PREFIX = "uxk_"
DEFAULT_CODE_TTL = 600
REF_RE = re.compile(r"^(?:(?P<editor>[a-z0-9]+(?:-[a-z0-9]+)*)/)?(?P<id>[a-z0-9]+(?:-[a-z0-9]+)*)(?:@(?P<version>\d+\.\d+\.\d+))?$")
_caido_hasta = 0.0


def _live(name: str):
    """Late-bind a symbol on this module so test patches and state stay shared."""
    module = sys.modules[__name__]

    def call(*args, **kwargs):
        return getattr(module, name)(*args, **kwargs)

    return call


class NoServer(RuntimeError):
    """No server configured or server is unreachable (with no usable cache)."""


class NotFound(LookupError):
    """Server does not have the requested system or version."""


class PaidRequired(PermissionError):
    """System requires purchase and this account does not own it (HTTP 402)."""


def server_url() -> str | None:
    if os.environ.get("UXYNGRAPHAR_SIN_RED"):
        return None
    settings = home_mod.leer_json(home_mod.ARCHIVO_FORMATO, {})
    url = os.environ.get("UXYNGRAPHAR_SERVIDOR") or (settings.get("servidor") if isinstance(settings, dict) else None)
    url = (url or DEFAULT_SERVER).rstrip("/")
    if not url.startswith(("https://", "http://127.0.0.1", "http://localhost")):
        raise NoServer(f"servidor \u00ab{url}\u00bb: solo https (o http en 127.0.0.1/localhost para pruebas)")
    return url


def cache_dir() -> Path:
    return home_mod.carpeta() / CACHE_DIR_NAME


def _request(
    path: str,
    data: bytes | None = None,
    headers: dict | None = None,
    method: str | None = None,
    timeout: float = NET_TIMEOUT,
):
    global _caido_hasta
    url = servidor()
    if not url:
        raise NoServer("sin red (UXYNGRAPHAR_SIN_RED)")
    if time.time() < _caido_hasta and data is None:
        raise NoServer(f"{url}: no respondi\u00f3 hace poco")
    req = urllib.request.Request(  # noqa: S310
        url + path, data=data, method=method,
        headers={"User-Agent": f"uxyngraphar/{spec.VERSION_MOTOR}", "Accept": "application/json", **(headers or {})},
    )
    try:
        return urllib.request.urlopen(req, timeout=timeout)  # noqa: S310
    except urllib.error.HTTPError as exc:
        if exc.code == 304:
            return exc
        detail = ""
        try:
            body = json.loads(exc.read().decode("utf-8"))
            detail = body.get("message") or body.get("error") or ""
            detail = "; ".join(detail) if isinstance(detail, list) else str(detail)
        except (ValueError, AttributeError, OSError):
            pass
        finally:
            exc.close()
        if exc.code == 404:
            raise NotFound(detail or f"no existe: {path}") from None
        if exc.code == 402:
            raise PaidRequired(detail or "es de pago: c\u00f3mpralo en el Mercado y vuelve a intentarlo") from None
        if exc.code == 401:
            raise PermissionError(detail or "sin sesi\u00f3n o caducada: uxyngraphar iniciar-sesion") from None
        raise NoServer(f"{url}{path}: HTTP {exc.code} {detail}".strip()) from None
    except (urllib.error.URLError, OSError) as exc:
        _caido_hasta = time.time() + FAIL_COOLDOWN
        raise NoServer(f"{url}: no responde ({getattr(exc, 'reason', exc)})") from None


def _get_json(path: str) -> dict:
    with _request(path) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _saved_index() -> dict:
    try:
        return json.loads((cache_dir() / INDEX_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def fetch_index(refresh: bool = False) -> dict:
    """Fetch remote catalog index (with ETag caching), falling back to saved index offline."""
    saved = _saved_index()
    fresh = saved and time.time() - saved.get("_recibido", 0) < INDEX_TTL
    if fresh and not refresh and saved.get("_servidor") == server_url():
        return saved
    try:
        headers = {"If-None-Match": saved["_etag"]} if saved.get("_etag") and saved.get("_servidor") == server_url() else {}
        with _request("/sistemas/indice", headers=headers, timeout=INDEX_TIMEOUT) as resp:
            if getattr(resp, "code", 200) == 304:
                data = saved
            else:
                data = json.loads(resp.read().decode("utf-8"))
                if not isinstance(data, dict) or not isinstance(data.get("sistemas"), list):
                    raise NoServer("el servidor devolvi\u00f3 un \u00edndice inv\u00e1lido")
                data["_etag"] = resp.headers.get("ETag", "")
        data.update(_recibido=time.time(), _servidor=server_url())
        cache_dir().mkdir(parents=True, exist_ok=True)
        (cache_dir() / INDEX_FILE).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return data
    except NoServer as err:
        if saved.get("sistemas") is not None:
            return saved
        raise NoServer(
            f"{err}. Sin red solo puedo usar el \u00faltimo \u00edndice guardado y a\u00fan no hay ninguno: "
            "se guarda solo la primera vez que buscas o instalas con red"
        ) from None


def _compatible_versions(system: dict) -> list[dict]:
    vers = [v for v in system.get("versiones", []) if not v.get("retirada") and spec.motor_compatible(v.get("motor") or ">=0.0")]
    return sorted(vers, key=lambda v: spec.version_tupla(v["version"]), reverse=True)


def available_versions(refresh: bool = False) -> dict[str, dict]:
    """Return latest engine-compatible remote version per system id."""
    out: dict[str, dict] = {}
    try:
        public = fetch_index(refresh).get("sistemas", [])
    except NoServer:
        public = []
        if not _sistemas_biblioteca():
            raise
    for item in _con_biblioteca(public):
        vers = _compatible_versions(item)
        if not vers:
            continue
        current = out.get(item["id"])
        if current and current["editor"] == artifact.EDITOR_POR_DEFECTO:
            continue
        if current and item.get("editor") != artifact.EDITOR_POR_DEFECTO:
            continue
        out[item["id"]] = {**vers[0], "editor": item.get("editor", artifact.EDITOR_POR_DEFECTO), "titulo": item.get("titulo", "")}
    return out


def resolve_ref(ref: str) -> dict:
    """Resolve `[editor/]id[@version]` against index + library."""
    match = REF_RE.match(ref.strip())
    if not match:
        raise ValueError(f"referencia \u00ab{ref}\u00bb: usa id, editor/id o editor/id@X.Y.Z")
    try:
        public = fetch_index().get("sistemas", [])
    except NoServer:
        public = []
        if not _sistemas_biblioteca():
            raise
    candidates = [
        s for s in _con_biblioteca(public)
        if s.get("id") == match["id"] and (not match["editor"] or s.get("editor") == match["editor"])
    ]
    if not candidates:
        raise NotFound(f"el servidor no tiene \u00ab{ref}\u00bb")
    if len(candidates) > 1:
        official = [s for s in candidates if s.get("editor") == artifact.EDITOR_POR_DEFECTO]
        if not official:
            editors = ", ".join(s["editor"] for s in candidates)
            raise ValueError(f"\u00ab{match['id']}\u00bb existe con varios editores ({editors}): usa editor/id")
        candidates = official
    (system,) = candidates
    if match["version"]:
        vers = [v for v in system.get("versiones", []) if v["version"] == match["version"]]
        if not vers:
            raise NotFound(f"\u00ab{system['editor']}/{system['id']}\u00bb no tiene la versi\u00f3n {match['version']}")
        if not spec.motor_compatible(vers[0].get("motor") or ">=0.0"):
            raise ValueError(f"{system['id']}@{match['version']} requiere motor {vers[0]['motor']} (este es {spec.VERSION_MOTOR})")
    else:
        vers = _compatible_versions(system)
        if not vers:
            raise NotFound(f"\u00ab{system['editor']}/{system['id']}\u00bb no tiene versiones para el motor {spec.VERSION_MOTOR}")
    return {"editor": system["editor"], "id": system["id"], **vers[0]}


def search_remote(query: str = "", family: str = "") -> list[dict]:
    """Search remote server, falling back to cached index offline."""
    try:
        qs = urllib.parse.urlencode({k: v for k, v in (("q", query), ("familia", family)) if v})
        data = _get_json("/sistemas" + (f"?{qs}" if qs else ""))
    except NoServer:
        saved = fetch_index().get("sistemas", [])
        words = [w for w in query.lower().split() if w]
        out = []
        for item in saved:
            haystack = " ".join([
                item.get("id", ""), item.get("titulo", ""), item.get("descripcion", ""),
                *item.get("etiquetas", []), *item.get("problemas", []),
            ]).lower()
            if all(w in haystack for w in words) and (not family or item.get("familia") == family):
                out.append(item)
        return out
    with contextlib.suppress(NoServer, NotFound, OSError, ValueError):
        fetch_index()
    return data.get("sistemas", data.get("items", [])) if isinstance(data, dict) else data


# 1.x compatibility aliases (defined before submodule imports)
artefacto, casa, kit_home, esp = artifact, home_mod, home_mod, spec
SERVIDOR_POR_DEFECTO, CARPETA_CACHE = DEFAULT_SERVER, CACHE_DIR_NAME
ARCHIVO_INDICE, ARCHIVO_BIBLIOTECA, ARCHIVO_SESION = INDEX_FILE, LIBRARY_FILE, SESSION_FILE
VIGENCIA_INDICE, SEGUNDOS_RED, SEGUNDOS_INDICE, PAUSA_TRAS_FALLO = INDEX_TTL, NET_TIMEOUT, INDEX_TIMEOUT, FAIL_COOLDOWN
MARCA_COMPLETO, REFERENCIA, PREFIJO_SESION, SEGUNDOS_POR_DEFECTO_CODIGO = COMPLETE_MARKER, REF_RE, SESSION_PREFIX, DEFAULT_CODE_TTL
_vivo, SinServidor, NoEncontrado, DePago = _live, NoServer, NotFound, PaidRequired
servidor, cache, _json, _indice_guardado = server_url, cache_dir, _get_json, _saved_index
_compatibles, resolver = _compatible_versions, resolve_ref


def _pedir(ruta: str, datos: bytes | None = None, cabeceras: dict | None = None, metodo: str | None = None, segundos: float = NET_TIMEOUT):
    return _request(ruta, data=datos, headers=cabeceras, method=metodo, timeout=segundos)


def indice(refrescar: bool = False) -> dict:
    return fetch_index(refresh=refrescar)


def versiones_disponibles(refrescar: bool = False) -> dict[str, dict]:
    return available_versions(refresh=refrescar)


def buscar(texto: str = "", familia: str = "") -> list[dict]:
    return search_remote(query=texto, family=familia)


from .remote_card import (  # noqa: E402, F401
    SesionRechazada, _autorizacion, _biblioteca_guardada, _con_biblioteca, _mensaje, _pedir_json,
    _sistemas_biblioteca, biblioteca, borrar_token, en_cache, ficha, guardar_token, limpiar_cache,
    nombre_equipo, olvidar_biblioteca, pedir_codigo, sesion, sincronizar, token, traer,
)
from .remote_query import (  # noqa: E402, F401
    cerrar_sesion, consultar_codigo, iniciar_sesion, login, logout, poll_device_code,
    publicar, publish_artifact, quien_soy, who_am_i,
)
