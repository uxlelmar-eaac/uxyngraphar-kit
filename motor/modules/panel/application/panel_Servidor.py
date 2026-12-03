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
import urllib.error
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

class Servidor(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, puerto: int, token: str, bienvenida: bool = False, inactividad: int | None = INACTIVIDAD,
                 sesion_web: str | None = None):
        ref: dict = {}
        super().__init__(("127.0.0.1", puerto), manejador(ref))
        ref["servidor"] = self
        self.token, self.bienvenida, self.inactividad = token, bienvenida, inactividad
        self.sesion_web = sesion_web or secrets.token_urlsafe(32)   # valor de la cookie de las pestañas
        self.codigos: dict[str, float] = {}
        self._candado_codigos = threading.Lock()
        self.latido = time.time()
        self.reiniciar = False

    def server_bind(self) -> None:
        # HTTPServer.server_bind resuelve el nombre del equipo (getfqdn) y en macOS, fuera de la terminal, se cuelga.
        socketserver.TCPServer.server_bind(self)
        host, puerto = self.server_address[:2]
        self.server_name, self.server_port = str(host), int(puerto)

    def nuevo_codigo(self) -> str:
        """Código de un solo uso para abrir el panel en una pestaña; caduca a los CODIGO_SEGUNDOS."""
        codigo = secrets.token_urlsafe(18)
        with self._candado_codigos:
            ahora = time.time()
            self.codigos = {c: t for c, t in self.codigos.items() if t > ahora}
            self.codigos[codigo] = ahora + CODIGO_SEGUNDOS
        return codigo

    def canjear(self, codigo: str) -> bool:
        with self._candado_codigos:
            caduca = self.codigos.pop(codigo, 0.0)
        return caduca > time.time()

    @property
    def url(self) -> str:
        """URL para una pestaña nueva (cada llamada da un código nuevo)."""
        return f"http://127.0.0.1:{self.server_address[1]}/#c={self.nuevo_codigo()}"

    def estado_latido(self) -> dict:
        """Lo que la pestaña necesita para notar un reinicio o una versión nueva: el pid y la versión de este proceso, y
        la versión activa instalada (si `autoactualizar` instaló otra mientras el panel seguía abierto, difieren)."""
        actual = rutas_panel.herramienta.version()
        activa = actual
        if rutas_panel.herramienta.instalada():
            try:
                activa = rutas_panel.herramienta.ar.version_activa(str(casa.carpeta())) or actual
            except (OSError, ValueError):
                activa = actual
        return {"pid": os.getpid(), "version": actual, "activa": activa}

    def sesion(self) -> dict:
        return {"bienvenida": self.bienvenida, "inactividad": self.inactividad, "pid": os.getpid(), **rutas_panel.version()}

    def cerrar(self, reiniciar: bool = False) -> bool:
        self.reiniciar = reiniciar
        threading.Timer(0.3, self.shutdown).start()
        return True

    def vigilar(self) -> None:
        """Apaga el servidor cuando ninguna pestaña manda latidos durante `inactividad` segundos."""
        def bucle():
            while self.inactividad:
                time.sleep(min(5, self.inactividad))
                if time.time() - self.latido > self.inactividad:
                    print("Panel cerrado: ninguna pestaña lo usa.")
                    self.shutdown()
                    return
        threading.Thread(target=bucle, daemon=True).start()


def crear_servidor(puerto: int = 0, token: str | None = None, bienvenida: bool = False,
                   inactividad: int | None = INACTIVIDAD, sesion_web: str | None = None) -> tuple[Servidor, str]:
    token = token or secrets.token_urlsafe(24)
    return Servidor(puerto, token, bienvenida, inactividad, sesion_web), token


def url_con_codigo(abierto: dict, bienvenida: bool = False) -> str:
    """URL de una pestaña nueva para el panel ya abierto: le pide un código de un solo uso con el token de panel.json."""
    puerto = abierto.get("port") or abierto["puerto"]
    for endpoint in ("/api/code", "/api/codigo"):
        pedido = urllib.request.Request(f"http://127.0.0.1:{puerto}{endpoint}", data=b"{}", method="POST",
                                        headers={"X-Uxyn-Token": abierto["token"], "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(pedido, timeout=3) as r:  # noqa: S310 - URL fija de 127.0.0.1
                ok = json.loads(r.read())["ok"]
                codigo = ok.get("code") or ok["codigo"]
                return f"http://127.0.0.1:{puerto}/#c={codigo}" + ("&bienvenida=1" if bienvenida else "")
        except urllib.error.HTTPError as exc:
            if exc.code == 404 and endpoint == "/api/code":
                continue
            raise
    raise RuntimeError("failed to request one-time panel code")


def panel_abierto() -> dict | None:
    """El panel que ya está escuchando en este equipo (puerto, token, pid) o None."""
    datos = casa.leer_json(ESTADO, None)
    if not isinstance(datos, dict) or not vivo(datos.get("pid")):
        return None
    puerto = datos.get("port") or datos.get("puerto")
    if not puerto:
        return None
    for endpoint in ("/api/session", "/api/sesion"):
        try:
            pedido = urllib.request.Request(f"http://127.0.0.1:{puerto}{endpoint}", headers={"X-Uxyn-Token": datos["token"]})
            with urllib.request.urlopen(pedido, timeout=2) as r:  # noqa: S310 - URL fija de 127.0.0.1
                return datos if r.status == 200 else None
        except urllib.error.HTTPError as exc:
            if exc.code == 404 and endpoint == "/api/session":
                continue
            return None
        except (OSError, ValueError, KeyError):
            return None
    return None


def _olvidar_estado(pid: int) -> None:
    datos = casa.leer_json(ESTADO, None)
    if isinstance(datos, dict) and datos.get("pid") == pid:
        (casa.carpeta() / ESTADO).unlink(missing_ok=True)


def _abrir(url: str) -> None:
    threading.Timer(0.3, lambda: webbrowser.open(url)).start()


def _reiniciar(puerto: int, token: str, sesion_web: str) -> int:
    """Arranca de nuevo el panel con la versión activa (tras actualizar), en el mismo puerto, con el mismo token y la
    misma sesión de las pestañas (que siguen funcionando sin volver a abrirse)."""
    lanzador = rutas_panel.herramienta.lanzador() if rutas_panel.herramienta.instalada() else ""
    orden = [sys.executable, lanzador] if lanzador else [sys.executable, str(Path(__file__).resolve().parents[3] / "uxyngraphar.py")]
    env = dict(os.environ, UXYNGRAPHAR_PANEL_TOKEN=token, UXYNGRAPHAR_PANEL_SESION=sesion_web)
    return subprocess.call([*orden, "panel", "--no-abrir", "--puerto", str(puerto)], env=env)


def _reabrir(abierto: dict, abrir: bool, bienvenida: bool) -> int:
    try:
        url = url_con_codigo(abierto, bienvenida)
    except (OSError, ValueError, KeyError):
        print("El panel está abierto pero no responde; ciérralo con «uxyngraphar panel --cerrar».", file=sys.stderr)
        return 1
    print(f"El panel ya está abierto en {url}")
    if abrir:
        webbrowser.open(url)
    return 0


def _desacoplado() -> dict:
    """Opciones de Popen para que el panel siga vivo al cerrar la terminal (y, en Windows, sin ventana de consola)."""
    if os.name != "nt":
        return {"start_new_session": True}
    return {"creationflags": 0x00000008 | 0x00000200}   # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP


def _python_sin_consola() -> str:
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    return str(pythonw) if os.name == "nt" and pythonw.is_file() else sys.executable


def lanzar(puerto: int = 0, abrir: bool = True, bienvenida: bool = False, mantener: bool = False,
           espera: float = 20) -> int:
    """Arranca el panel en su propio proceso, independiente de la terminal, y vuelve en cuanto responde."""
    abierto = panel_abierto()
    if abierto:
        return _reabrir(abierto, abrir, bienvenida)
    orden = [_python_sin_consola(), str(Path(__file__).resolve().parents[3] / "uxyngraphar.py"), "panel", "--primer-plano",
             "--no-abrir", "--puerto", str(puerto)] + (["--bienvenida"] if bienvenida else []) + (["--mantener"] if mantener else [])
    registro = casa.carpeta() / "panel.log"
    registro.parent.mkdir(parents=True, exist_ok=True)
    with open(registro, "ab") as salida:
        proceso = subprocess.Popen(orden, stdin=subprocess.DEVNULL, stdout=salida, stderr=subprocess.STDOUT,
                                   env=dict(os.environ, PYTHONIOENCODING="utf-8"), close_fds=True, **_desacoplado())
    procesos.LANZADOS[proceso.pid] = proceso
    limite = time.time() + espera
    while time.time() < limite:
        abierto = panel_abierto()
        if abierto and abierto.get("pid") == proceso.pid:
            url = url_con_codigo(abierto, bienvenida)
            print(f"Panel uxyngraphar abierto en {url}")
            print("Sigue abierto aunque cierres esta terminal. Para cerrarlo: «Cerrar el panel» en el propio panel o "
                  "`uxyngraphar panel --cerrar`" + ("." if mantener else "; también se cierra solo si no queda ninguna pestaña abierta."))
            if abrir:
                webbrowser.open(url)
            return 0
        if proceso.poll() is not None:
            break
        time.sleep(0.2)
    if proceso.poll() is None:
        proceso.terminate()
        try:
            proceso.wait(5)
        except subprocess.TimeoutExpired:
            proceso.kill()
            proceso.wait(5)
    cola = registro.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-10:]
    print("No pude abrir el panel." + ("\n" + "\n".join(cola) if cola else "") + f"\nRegistro: {registro}", file=sys.stderr)
    return 1


def cerrar_abierto(excepto_pid: int | None = None) -> dict | None:
    """Cierra el panel abierto en este equipo (si no es este mismo proceso). Devuelve el que había, o None."""
    abierto = panel_abierto()
    if not abierto or abierto.get("pid") == (excepto_pid or os.getpid()):
        return None
    try:
        pedido = urllib.request.Request(f"http://127.0.0.1:{abierto['puerto']}/api/cerrar", data=b"{}", method="POST",
                                        headers={"X-Uxyn-Token": abierto["token"], "Content-Type": "application/json"})
        urllib.request.urlopen(pedido, timeout=3).close()  # noqa: S310 - URL fija de 127.0.0.1
    except OSError:
        pass
    for _ in range(20):
        if not vivo(abierto.get("pid")):
            break
        time.sleep(0.2)
    return abierto


def servir(puerto: int = 0, abrir: bool = True, bienvenida: bool = False, mantener: bool = False) -> int:
    abierto = panel_abierto()
    if abierto:
        return _reabrir(abierto, abrir, bienvenida)
    auditoria.ORIGEN["valor"] = "panel"
    servidor, token = crear_servidor(puerto, os.environ.pop("UXYNGRAPHAR_PANEL_TOKEN", None), bienvenida,
                                     None if mantener else INACTIVIDAD, os.environ.pop("UXYNGRAPHAR_PANEL_SESION", None))
    puerto_real = servidor.server_address[1]
    casa.escribir_json(ESTADO, {"puerto": puerto_real, "token": token, "pid": os.getpid()}, privado=True)
    url = servidor.url
    print(f"Panel uxyngraphar en {url}\nCtrl+C para cerrarlo (libera el puerto). "
          + ("" if mantener else "Se cierra solo si no queda ninguna pestaña abierta."), flush=True)
    if abrir:
        _abrir(url)
    rutas_panel.sincronizar_en_fondo()
    if not os.environ.get("UXYNGRAPHAR_SIN_RESPALDO_AUTO"):
        __import__("respaldo_github").vigilar()
    servidor.vigilar()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()
        _olvidar_estado(os.getpid())
    if servidor.reiniciar:
        return _reiniciar(puerto_real, token, servidor.sesion_web)
    return 0

from .panel import manejador, vivo  # noqa: E402

