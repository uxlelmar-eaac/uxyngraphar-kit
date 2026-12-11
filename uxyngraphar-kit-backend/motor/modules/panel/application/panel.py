"""Local HTTP panel server for uxyngraphar: serves `uxyngraphar-kit-frontend/` and the `rutas_panel` API.

Binds strictly to 127.0.0.1, enforces Host/Origin checks and CSP headers, uses
one-time login codes exchanged for an HttpOnly SameSite=Strict cookie (`uxyn_sesion`),
and auto-shuts down after IDLE_TIMEOUT seconds without tab heartbeats.
"""
from __future__ import annotations

import json
import os
import secrets
import time
import webbrowser  # noqa: F401
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import audit
import error_hints
import kit_home as home_mod
import procesos as procs
import rutas_panel as panel_routes

def _frontend_dir() -> Path:
    """Locate `uxyngraphar-kit-frontend/` in an installed version (`parents[4]`) or repo checkout (`parents[5]`)."""
    here = Path(__file__).resolve()
    for ancestor in (here.parents[4], here.parents[5]):
        candidate = ancestor / "uxyngraphar-kit-frontend"
        if candidate.is_dir():
            return candidate
    legacy = here.parents[3] / "web"
    return legacy if legacy.is_dir() else here.parents[4] / "uxyngraphar-kit-frontend"


# Frontend del panel: carpeta propia del kit (en versiones instaladas en parents[4] y en el repo en parents[5]).
WEB = _frontend_dir()
STATE_FILE = "panel.json"
IDLE_TIMEOUT = 120
MAX_BODY = 1024 * 1024
MAX_IMPORT_BODY = 28 * 1024 * 1024
CODE_TTL = 60
COOKIE = "uxyn_sesion"
SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Cache-Control": "no-store",
}
ERROR_LOG_REL = "registros/panel.log"
MAX_LOG_BYTES = 512 * 1024
MIME_TYPES = {
    ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png",
    ".json": "application/json; charset=utf-8", ".ico": "image/x-icon", ".woff2": "font/woff2",
}
ALLOWED_METHODS = "GET, POST"
HTTP_ERRORS = {
    400: ("pedido_invalido", "pedido mal formado"),
    404: ("no_encontrado", "no encontrado"),
    405: ("metodo_no_permitido", "m\u00e9todo no permitido: el panel solo acepta GET y POST"),
    408: ("tiempo_agotado", "el pedido tard\u00f3 demasiado"),
    413: ("pedido_demasiado_grande", "pedido demasiado grande"),
    414: ("ruta_demasiado_larga", "la direcci\u00f3n es demasiado larga"),
    431: ("cabeceras_demasiado_grandes", "las cabeceras son demasiado grandes"),
    505: ("version_http_no_admitida", "versi\u00f3n de HTTP no admitida"),
}


def _code_and_message(exc: BaseException) -> tuple[str, str, str, str]:
    code, action = panel_routes.codigo_error(exc)
    message = home_mod.mensaje_de_error(exc)
    pista, _doc = error_hints.hint_for(message)
    return code, message, action, pista


def log_error(context: str) -> str:
    """Append current exception traceback to registros/panel.log, rotating past MAX_LOG_BYTES."""
    import traceback

    path = home_mod.carpeta() / ERROR_LOG_REL
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_file() and path.stat().st_size > MAX_LOG_BYTES:
            os.replace(path, path.with_name(path.name + ".1"))
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"--- {time.strftime('%Y-%m-%d %H:%M:%S')} {context}\n{traceback.format_exc()}\n")
    except OSError:
        pass
    return str(path)


def static_file(url_path: str) -> Path | None:
    """Resolve a static file under `web/`, returning None if missing or outside `web/`."""
    rel = unquote(url_path).lstrip("/") or "index.html"
    target = (WEB / rel).resolve()
    if WEB.resolve() not in target.parents or not target.is_file() or target.suffix not in MIME_TYPES:
        return None
    return target


def make_handler(server_ref: dict):
    class PanelHandler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def _respond(self, status: int, body: bytes, content_type: str = "application/json; charset=utf-8",
                     extra: dict | None = None) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            for key, val in {**SECURITY_HEADERS, **(extra or {})}.items():
                self.send_header(key, val)
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, data, extra: dict | None = None) -> None:
            self._respond(status, json.dumps(data, ensure_ascii=False, default=str).encode("utf-8"), extra=extra)

        def _error(self, status: int, code: str, message: str, action: str = "", pista: str = "", **more) -> None:
            self._json(status, {"error": {"codigo": code, "mensaje": message, "accion": action, "pista": pista}, **more})

        def _valid_host(self) -> bool:
            port = server_ref["servidor"].server_address[1]
            return (self.headers.get("Host") or "") in (f"127.0.0.1:{port}", f"localhost:{port}")

        def _valid_origin(self) -> bool:
            origin = self.headers.get("Origin")
            port = server_ref["servidor"].server_address[1]
            return origin is None or origin in (f"http://127.0.0.1:{port}", f"http://localhost:{port}")

        def _authorized(self) -> bool:
            srv = server_ref["servidor"]
            token = self.headers.get("X-Uxyn-Token")
            if token is not None:
                return secrets.compare_digest(token.encode("utf-8"), srv.token.encode("utf-8"))
            cookie: SimpleCookie = SimpleCookie()
            try:
                cookie.load(self.headers.get("Cookie") or "")
            except CookieError:
                return False
            value = cookie[COOKIE].value if COOKIE in cookie else ""
            return bool(value) and secrets.compare_digest(value.encode("utf-8"), srv.sesion_web.encode("utf-8"))

        def _redeem(self, data: dict) -> None:
            srv = server_ref["servidor"]
            if not srv.canjear(str(data.get("code") or data.get("codigo") or "")):
                return self._error(
                    403, "codigo_caducado",
                    "c\u00f3digo caducado o ya usado: abre el panel de nuevo con el comando uxyngraphar",
                    "abrir_de_nuevo",
                )
            cookie_hdr = f"{COOKIE}={srv.sesion_web}; HttpOnly; SameSite=Strict; Path=/"
            return self._json(200, {"ok": True}, {"Set-Cookie": cookie_hdr})

        def _api(self, method: str, data: dict) -> None:
            import api_aliases
            import registros_panel

            srv = server_ref["servidor"]
            route = api_aliases.resolve_handler_path(urlparse(self.path).path)
            started = time.time()

            def _log(status: int, detail: str = "") -> None:
                registros_panel.anotar(metodo=method, ruta=route, codigo=status, ms=(time.time() - started) * 1000, detalle=detail)

            if method == "GET" and route == "/api/i18n":
                import i18n
                return self._json(200, {"ok": i18n.panel_bundle(data.get("lang"))})
            if method == "POST" and route == "/api/redeem":
                return self._redeem(data)
            if not self._authorized():
                _log(403, "sin_sesion")
                return self._error(403, "sin_sesion", "token inv\u00e1lido", "abrir_de_nuevo")
            srv.latido = time.time()

            def _set_lang(payload: dict) -> dict:
                import i18n
                code = i18n.set_lang(str(payload.get("lang") or ""))
                settings = home_mod.leer_json(home_mod.ARCHIVO_FORMATO, {})
                home_mod.escribir_json(home_mod.ARCHIVO_FORMATO, {**(settings if isinstance(settings, dict) else {}), "lang": code})
                return i18n.panel_bundle(code)

            builtins = {
                "GET /api/session": lambda _d: srv.sesion(),
                "POST /api/heartbeat": lambda _d: srv.estado_latido(),
                "POST /api/code": lambda _d: (lambda c: {"codigo": c, "code": c})(srv.nuevo_codigo()),  # noqa: PLC3002
                "POST /api/settings/lang": _set_lang,
                "POST /api/close": lambda _d: srv.cerrar(),
                "POST /api/restart": lambda _d: srv.cerrar(reiniciar=True),
            }
            handler = builtins.get(f"{method} {route}") or (panel_routes.GET if method == "GET" else panel_routes.POST).get(route)
            if not handler:
                _log(404, "ruta desconocida")
                return self._error(404, "ruta_desconocida", "ruta desconocida")
            audit_action = str(panel_routes.AUDITADAS.get(route) or "") if method == "POST" and not data.get("simular") else ""

            def record_audit(err: str = "") -> None:
                if audit_action:
                    ids = data.get("ids") or ([data["id"]] if isinstance(data.get("id"), str) else [])
                    extra = {"repos": data["repos"]} if isinstance(data.get("repos"), list) else {}
                    audit.registrar(audit_action, str(data.get("repo") or ""), list(ids) if isinstance(ids, list) else [], error=err, **extra)

            try:
                result = handler(data)
            except panel_routes.ERRORES_CONFLICTO + panel_routes.ERRORES_USUARIO as exc:
                status = panel_routes.estado_http(exc)
                record_audit(str(exc))
                _log(status, str(exc))
                return self._error(status, *_code_and_message(exc))
            except Exception as exc:  # noqa: BLE001
                record_audit(f"{type(exc).__name__}: {exc}")
                log_path = log_error(f"{method} {route}")
                _log(500, f"{type(exc).__name__}: {exc}")
                return self._error(500, "error_interno", "error interno", "ver_registro",
                                   detalle=f"{type(exc).__name__}: {exc}", registro=log_path)
            record_audit()
            _log(200)
            self._json(200, {"ok": result})
            dry_run = bool(data.get("dry_run") or data.get("simular"))
            scope = data.get("scope") if "scope" in data else data.get("alcance")
            if api_aliases.is_uninstall_path(route) and not dry_run and scope in ("all", "tool", "todo", "herramienta", None):
                srv.cerrar()

        def do_GET(self):  # noqa: N802
            if not self._valid_host():
                return self._error(403, "host_no_permitido", "Host no permitido")
            url = urlparse(self.path)
            if url.path.startswith("/api/"):
                return self._api("GET", {k: v[0] for k, v in parse_qs(url.query).items()})
            asset = static_file(url.path)
            if not asset:
                return self._respond(404, b"no encontrado", "text/plain; charset=utf-8")
            self._respond(200, asset.read_bytes(), MIME_TYPES[asset.suffix])

        def send_error(self, code, message=None, explain=None):
            status = 405 if code == 501 else code
            err_code, err_msg = HTTP_ERRORS.get(status, ("error_http", f"error HTTP {status}"))
            body = json.dumps({"error": {"codigo": err_code, "mensaje": err_msg, "accion": ""}}, ensure_ascii=False).encode("utf-8")
            try:
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Connection", "close")
                if status == 405:
                    self.send_header("Allow", ALLOWED_METHODS)
                for key, val in SECURITY_HEADERS.items():
                    self.send_header(key, val)
                self.end_headers()
                if getattr(self, "command", "") != "HEAD" and status >= 200 and status not in (204, 304):
                    self.wfile.write(body)
            except OSError:
                pass
            self.close_connection = True

        def _method_not_allowed(self):
            self.send_error(405)

        do_HEAD = do_PUT = do_DELETE = do_PATCH = do_OPTIONS = do_TRACE = do_CONNECT = _method_not_allowed

        def do_POST(self):  # noqa: N802
            if not self._valid_host() or not self._valid_origin():
                self.close_connection = True
                return self._error(403, "origen_no_permitido", "Host u Origin no permitido")
            raw_len = (self.headers.get("Content-Length") or "0").strip()
            if not raw_len.isdigit():
                self.close_connection = True
                return self._error(400, "content_length_invalido", "Content-Length no v\u00e1lido")
            length = int(raw_len)
            import api_aliases
            if length > (MAX_IMPORT_BODY if api_aliases.is_import_path(self.path) else MAX_BODY):
                self.close_connection = True
                return self._error(413, "pedido_demasiado_grande", f"pedido demasiado grande (m\u00e1ximo {MAX_BODY // 1024} KiB)")
            try:
                data = json.loads(self.rfile.read(length) or b"{}")
            except ValueError:
                return self._error(400, "json_invalido", "JSON inv\u00e1lido")
            self._api("POST", data if isinstance(data, dict) else {})

    return PanelHandler


is_alive = procs.vivo

# 1.x compatibility aliases
casa, kit_home, auditoria, procesos, rutas_panel = home_mod, home_mod, audit, procs, panel_routes
ESTADO, INACTIVIDAD, MAX_CUERPO, MAX_CUERPO_IMPORTAR = STATE_FILE, IDLE_TIMEOUT, MAX_BODY, MAX_IMPORT_BODY
CODIGO_SEGUNDOS, CABECERAS_SEGURIDAD, REGISTRO_ERRORES = CODE_TTL, SECURITY_HEADERS, ERROR_LOG_REL
MAX_REGISTRO, TIPOS, METODOS, ERRORES_HTTP = MAX_LOG_BYTES, MIME_TYPES, ALLOWED_METHODS, HTTP_ERRORS
_codigo_y_mensaje, registrar_error, estatico, manejador = _code_and_message, log_error, static_file, make_handler
vivo = _vivo = is_alive

from .panel_server import (  # noqa: E402, F401
    PanelServer, Servidor, _abrir, _desacoplado, _olvidar_estado, _python_sin_consola,
    _reabrir, _reiniciar, cerrar_abierto, close_running, crear_servidor, create_server,
    lanzar, launch, panel_abierto, running_panel, serve, servir, url_con_codigo, url_with_code,
)
