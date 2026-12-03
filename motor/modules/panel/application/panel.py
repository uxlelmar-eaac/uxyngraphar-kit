"""Servidor del panel de uxyngraphar: sirve `web/` y la API de `rutas_panel.py`.

Solo escucha en 127.0.0.1. La URL que se abre lleva un código de un solo uso (caduca a los CODIGO_SEGUNDOS) que la página
canjea por una cookie HttpOnly y SameSite=Strict; el token de `panel.json` queda solo para la CLI (cabecera X-Uxyn-Token).
Rechaza un Host que no sea 127.0.0.1 o localhost (DNS rebinding) y un Origin ajeno en los POST, y envía CSP en todas las
respuestas. Hay un solo panel por equipo
(`panel.json` en la carpeta de uxyngraphar): si ya hay uno abierto, se reabre en el navegador. Se cierra solo cuando
ninguna pestaña lo usa durante INACTIVIDAD segundos, y libera el puerto.
"""
from __future__ import annotations
import json
import os
import secrets
import socketserver
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from http.cookies import CookieError, SimpleCookie
from urllib.parse import parse_qs, unquote, urlparse
import auditoria
import casa
import procesos
import rutas_panel
WEB = Path(__file__).resolve().parents[3] / "web"
ESTADO = "panel.json"
INACTIVIDAD = 120
MAX_CUERPO = 1024 * 1024
MAX_CUERPO_IMPORTAR = 28 * 1024 * 1024   # un zip de hasta 20 MB en base64
CODIGO_SEGUNDOS = 60
COOKIE = "uxyn_sesion"
CABECERAS_SEGURIDAD = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Cache-Control": "no-store",
}
REGISTRO_ERRORES = "registros/panel.log"
MAX_REGISTRO = 512 * 1024
TIPOS = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".svg": "image/svg+xml", ".png": "image/png", ".json": "application/json; charset=utf-8", ".ico": "image/x-icon",
         ".woff2": "font/woff2"}
def _codigo_y_mensaje(e: BaseException) -> tuple[str, str, str]:
    codigo, accion = rutas_panel.codigo_error(e)
    return codigo, casa.mensaje_de_error(e), accion
METODOS = "GET, POST"
ERRORES_HTTP = {400: ("pedido_invalido", "pedido mal formado"), 404: ("no_encontrado", "no encontrado"),
                405: ("metodo_no_permitido", "método no permitido: el panel solo acepta GET y POST"),
                408: ("tiempo_agotado", "el pedido tardó demasiado"), 413: ("pedido_demasiado_grande", "pedido demasiado grande"),
                414: ("ruta_demasiado_larga", "la dirección es demasiado larga"),
                431: ("cabeceras_demasiado_grandes", "las cabeceras son demasiado grandes"),
                505: ("version_http_no_admitida", "versión de HTTP no admitida")}
def registrar_error(contexto: str) -> str:
    """Anota la excepción en curso (con su traceback) en registros/panel.log de la carpeta de uxyngraphar; al pasar de
    MAX_REGISTRO, el registro anterior pasa a panel.log.1. Devuelve la ruta del registro."""
    import traceback
    ruta = casa.carpeta() / REGISTRO_ERRORES
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        if ruta.is_file() and ruta.stat().st_size > MAX_REGISTRO:
            os.replace(ruta, ruta.with_name(ruta.name + ".1"))
        with open(ruta, "a", encoding="utf-8") as f:
            f.write(f"--- {time.strftime('%Y-%m-%d %H:%M:%S')} {contexto}\n{traceback.format_exc()}\n")
    except OSError:
        pass
    return str(ruta)
def estatico(ruta_url: str) -> Path | None:
    """Archivo de `web/` para la ruta pedida; None si no existe o intenta salirse de `web/`."""
    rel = unquote(ruta_url).lstrip("/") or "index.html"
    destino = (WEB / rel).resolve()
    if WEB.resolve() not in destino.parents or not destino.is_file() or destino.suffix not in TIPOS:
        return None
    return destino
def manejador(servidor_ref: dict):
    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def _responder(self, codigo: int, cuerpo: bytes, tipo: str = "application/json; charset=utf-8",
                       extra: dict | None = None) -> None:
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(cuerpo)))
            for clave, valor in {**CABECERAS_SEGURIDAD, **(extra or {})}.items():
                self.send_header(clave, valor)
            self.end_headers()
            self.wfile.write(cuerpo)

        def _json(self, codigo: int, datos, extra: dict | None = None) -> None:
            self._responder(codigo, json.dumps(datos, ensure_ascii=False, default=str).encode("utf-8"), extra=extra)

        def _error(self, estado: int, codigo: str, mensaje: str, accion: str = "", **mas) -> None:
            """Todos los errores de la API: {"error": {codigo, mensaje, accion}} (M-25)."""
            self._json(estado, {"error": {"codigo": codigo, "mensaje": mensaje, "accion": accion}, **mas})

        def _host_valido(self) -> bool:
            puerto = servidor_ref["servidor"].server_address[1]
            return (self.headers.get("Host") or "") in (f"127.0.0.1:{puerto}", f"localhost:{puerto}")

        def _origen_valido(self) -> bool:
            origen = self.headers.get("Origin")
            puerto = servidor_ref["servidor"].server_address[1]
            return origen is None or origen in (f"http://127.0.0.1:{puerto}", f"http://localhost:{puerto}")

        def _autorizado(self) -> bool:
            srv = servidor_ref["servidor"]
            token = self.headers.get("X-Uxyn-Token")
            if token is not None:
                return secrets.compare_digest(token.encode("utf-8"), srv.token.encode("utf-8"))
            galleta: SimpleCookie = SimpleCookie()
            try:
                galleta.load(self.headers.get("Cookie") or "")
            except CookieError:
                return False
            valor = galleta[COOKIE].value if COOKIE in galleta else ""
            return bool(valor) and secrets.compare_digest(valor.encode("utf-8"), srv.sesion_web.encode("utf-8"))

        def _canjear(self, datos: dict) -> None:
            srv = servidor_ref["servidor"]
            if not srv.canjear(str(datos.get("code") or datos.get("codigo") or "")):
                return self._error(403, "codigo_caducado", "código caducado o ya usado: abre el panel de nuevo con el comando uxyngraphar", "abrir_de_nuevo")
            galleta = f"{COOKIE}={srv.sesion_web}; HttpOnly; SameSite=Strict; Path=/"
            return self._json(200, {"ok": True}, {"Set-Cookie": galleta})

        def _api(self, metodo: str, datos: dict) -> None:
            import api_aliases
            import registros_panel
            srv = servidor_ref["servidor"]
            ruta = api_aliases.resolve_handler_path(urlparse(self.path).path)
            t0 = time.time()
            def _log(codigo: int, detalle: str = "") -> None:
                registros_panel.anotar(metodo=metodo, ruta=ruta, codigo=codigo,
                                       ms=(time.time() - t0) * 1000, detalle=detalle)
            if metodo == "GET" and ruta == "/api/i18n":
                import i18n
                return self._json(200, {"ok": i18n.panel_bundle(datos.get("lang"))})
            if metodo == "POST" and ruta == "/api/canjear":
                return self._canjear(datos)
            if not self._autorizado():
                _log(403, "sin_sesion")
                return self._error(403, "sin_sesion", "token inválido", "abrir_de_nuevo")
            srv.latido = time.time()
            def _set_lang(d: dict) -> dict:
                import i18n
                code = i18n.set_lang(str(d.get("lang") or ""))
                ajustes = casa.leer_json(casa.ARCHIVO_FORMATO, {})
                casa.escribir_json(casa.ARCHIVO_FORMATO, {**(ajustes if isinstance(ajustes, dict) else {}), "lang": code})
                return i18n.panel_bundle(code)
            propias = {"GET /api/sesion": lambda d: srv.sesion(), "POST /api/latido": lambda d: srv.estado_latido(),
                       "POST /api/codigo": lambda d: {"codigo": srv.nuevo_codigo()},
                       "POST /api/settings/lang": _set_lang,
                       "POST /api/cerrar": lambda d: srv.cerrar(), "POST /api/reiniciar": lambda d: srv.cerrar(reiniciar=True)}
            funcion = propias.get(f"{metodo} {ruta}") or (rutas_panel.GET if metodo == "GET" else rutas_panel.POST).get(ruta)
            if not funcion:
                _log(404, "ruta desconocida")
                return self._error(404, "ruta_desconocida", "ruta desconocida")
            accion = str(rutas_panel.AUDITADAS.get(ruta) or "") if metodo == "POST" and not datos.get("simular") else ""
            def auditar(error: str = "") -> None:
                if accion:
                    ids = datos.get("ids") or ([datos["id"]] if isinstance(datos.get("id"), str) else [])
                    auditoria.registrar(accion, str(datos.get("repo") or ""), list(ids) if isinstance(ids, list) else [], error=error,
                                        **({"repos": datos["repos"]} if isinstance(datos.get("repos"), list) else {}))
            try:
                resultado = funcion(datos)
            except rutas_panel.ERRORES_CONFLICTO + rutas_panel.ERRORES_USUARIO as e:
                estado = rutas_panel.estado_http(e)
                auditar(str(e))
                _log(estado, str(e))
                return self._error(estado, *_codigo_y_mensaje(e))
            except Exception as e:  # noqa: BLE001 - un fallo no previsto responde 500 con JSON y queda en el registro
                auditar(f"{type(e).__name__}: {e}")
                registro = registrar_error(f"{metodo} {ruta}")
                _log(500, f"{type(e).__name__}: {e}")
                return self._error(500, "error_interno", "error interno", "ver_registro", detalle=f"{type(e).__name__}: {e}", registro=registro)
            auditar()
            _log(200)
            self._json(200, {"ok": resultado})
            dry_run = bool(datos.get("dry_run") or datos.get("simular"))
            scope = datos.get("scope") if "scope" in datos else datos.get("alcance")
            if api_aliases.is_uninstall_path(ruta) and not dry_run and scope in ("all", "tool", "todo", "herramienta", None):
                srv.cerrar()   # la herramienta ya no está: el panel se apaga y libera el puerto

        def do_GET(self):  # noqa: N802
            if not self._host_valido():
                return self._error(403, "host_no_permitido", "Host no permitido")
            url = urlparse(self.path)
            if url.path.startswith("/api/"):
                return self._api("GET", {k: v[0] for k, v in parse_qs(url.query).items()})
            archivo = estatico(url.path)
            if not archivo:
                return self._responder(404, b"no encontrado", "text/plain; charset=utf-8")
            self._responder(200, archivo.read_bytes(), TIPOS[archivo.suffix])

        def send_error(self, code, message=None, explain=None):
            """Los errores que produce el propio servidor HTTP (método no admitido, petición mal formada…) también en
            JSON y en español, como los de la API, en vez de la página HTML en inglés de http.server."""
            estado = 405 if code == 501 else code
            codigo, mensaje = ERRORES_HTTP.get(estado, ("error_http", f"error HTTP {estado}"))
            cuerpo = json.dumps({"error": {"codigo": codigo, "mensaje": mensaje, "accion": ""}}, ensure_ascii=False).encode("utf-8")
            try:
                self.send_response(estado)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(cuerpo)))
                self.send_header("Connection", "close")
                if estado == 405:
                    self.send_header("Allow", METODOS)
                for clave, valor in CABECERAS_SEGURIDAD.items():
                    self.send_header(clave, valor)
                self.end_headers()
                if getattr(self, "command", "") != "HEAD" and estado >= 200 and estado not in (204, 304):
                    self.wfile.write(cuerpo)
            except OSError:
                pass
            self.close_connection = True

        def _no_permitido(self):
            self.send_error(405)

        do_HEAD = do_PUT = do_DELETE = do_PATCH = do_OPTIONS = do_TRACE = do_CONNECT = _no_permitido

        def do_POST(self):  # noqa: N802
            if not self._host_valido() or not self._origen_valido():
                self.close_connection = True
                return self._error(403, "origen_no_permitido", "Host u Origin no permitido")
            texto = (self.headers.get("Content-Length") or "0").strip()
            if not texto.isdigit():   # ni negativo ni no numérico: con -1 se leería hasta el final de la conexión
                self.close_connection = True
                return self._error(400, "content_length_invalido", "Content-Length no válido")
            largo = int(texto)
            import api_aliases
            if largo > (MAX_CUERPO_IMPORTAR if api_aliases.is_import_path(self.path) else MAX_CUERPO):
                self.close_connection = True
                return self._error(413, "pedido_demasiado_grande", f"pedido demasiado grande (máximo {MAX_CUERPO // 1024} KiB)")
            try:
                datos = json.loads(self.rfile.read(largo) or b"{}")
            except ValueError:
                return self._error(400, "json_invalido", "JSON inválido")
            self._api("POST", datos if isinstance(datos, dict) else {})

    return Manejador
vivo = procesos.vivo
_vivo = vivo   # nombre anterior

from .panel_Servidor import Servidor, crear_servidor, url_con_codigo, panel_abierto, _olvidar_estado, _abrir, _reiniciar, _reabrir, _desacoplado, _python_sin_consola, lanzar, cerrar_abierto, servir  # noqa: E402

