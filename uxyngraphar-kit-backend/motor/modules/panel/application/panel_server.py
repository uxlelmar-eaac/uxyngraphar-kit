"""Panel HTTP server lifecycle: startup, background launch, reopen, and shutdown."""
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
from http.server import ThreadingHTTPServer
from pathlib import Path

import audit as audit
import kit_home as home_mod
import procesos as procs
import rutas_panel as panel_routes

STATE_FILE = "panel.json"
IDLE_TIMEOUT = 120
CODE_TTL = 60


class PanelServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(
        self,
        port: int,
        token: str,
        welcome: bool = False,
        idle_timeout: int | None = IDLE_TIMEOUT,
        web_session: str | None = None,
    ):
        ref: dict = {}
        super().__init__(("127.0.0.1", port), make_handler(ref))
        ref["servidor"] = self
        self.token, self.bienvenida, self.inactividad = token, welcome, idle_timeout
        self.sesion_web = web_session or secrets.token_urlsafe(32)
        self.codigos: dict[str, float] = {}
        self._codes_lock = threading.Lock()
        self.latido = time.time()
        self.reiniciar = False

    def server_bind(self) -> None:
        # Avoid HTTPServer.server_bind calling socket.getfqdn() (can stall on macOS).
        socketserver.TCPServer.server_bind(self)
        host, port = self.server_address[:2]
        self.server_name, self.server_port = str(host), int(port)

    def new_code(self) -> str:
        """Issue a one-time login code valid for CODE_TTL seconds."""
        code = secrets.token_urlsafe(18)
        with self._codes_lock:
            now = time.time()
            self.codigos = {c: t for c, t in self.codigos.items() if t > now}
            self.codigos[code] = now + CODE_TTL
        return code

    def redeem(self, code: str) -> bool:
        with self._codes_lock:
            expires = self.codigos.pop(code, 0.0)
        return expires > time.time()

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server_address[1]}/#c={self.new_code()}"

    def heartbeat_status(self) -> dict:
        """Return PID, running version, and active installed version for tab heartbeats."""
        current = panel_routes.herramienta.version()
        active = current
        if panel_routes.herramienta.instalada():
            try:
                active = panel_routes.herramienta.ar.version_activa(str(home_mod.carpeta())) or current
            except (OSError, ValueError):
                active = current
        return {"pid": os.getpid(), "version": current, "activa": active}

    def session_info(self) -> dict:
        return {"bienvenida": self.bienvenida, "inactividad": self.inactividad, "pid": os.getpid(), **panel_routes.version()}

    def close(self, restart: bool = False) -> bool:
        self.reiniciar = restart
        threading.Timer(0.3, self.shutdown).start()
        return True

    def watch(self) -> None:
        """Shut down the server when no tab sends a heartbeat for `inactividad` seconds."""
        def loop():
            while self.inactividad:
                time.sleep(min(5, self.inactividad))
                if time.time() - self.latido > self.inactividad:
                    print("Panel cerrado: ninguna pesta\u00f1a lo usa.")
                    self.shutdown()
                    return
        threading.Thread(target=loop, daemon=True).start()

    # 1.x method aliases
    nuevo_codigo = new_code
    canjear = redeem
    estado_latido = heartbeat_status
    sesion = session_info
    vigilar = watch

    def cerrar(self, reiniciar: bool = False) -> bool:
        return self.close(restart=reiniciar)


def create_server(
    port: int = 0,
    token: str | None = None,
    welcome: bool = False,
    idle_timeout: int | None = IDLE_TIMEOUT,
    web_session: str | None = None,
) -> tuple[PanelServer, str]:
    token = token or secrets.token_urlsafe(24)
    return PanelServer(port, token, welcome, idle_timeout, web_session), token


def url_with_code(opened: dict, welcome: bool = False) -> str:
    """Request a fresh one-time code from an already running panel and return its URL."""
    port = opened.get("port") or opened["puerto"]
    for endpoint in ("/api/code", "/api/codigo"):
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}{endpoint}", data=b"{}", method="POST",
            headers={"X-Uxyn-Token": opened["token"], "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=3) as resp:  # noqa: S310
                ok = json.loads(resp.read())["ok"]
                code = ok.get("code") or ok["codigo"]
                return f"http://127.0.0.1:{port}/#c={code}" + ("&bienvenida=1" if welcome else "")
        except urllib.error.HTTPError as exc:
            if exc.code == 404 and endpoint == "/api/code":
                continue
            raise
    raise RuntimeError("failed to request one-time panel code")


def running_panel() -> dict | None:
    """Return active panel state dict (puerto, token, pid) if alive and responding, else None."""
    data = home_mod.leer_json(STATE_FILE, None)
    if not isinstance(data, dict) or not is_alive(data.get("pid")):
        return None
    port = data.get("port") or data.get("puerto")
    if not port:
        return None
    for endpoint in ("/api/session", "/api/sesion"):
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{port}{endpoint}", headers={"X-Uxyn-Token": data["token"]})
            with urllib.request.urlopen(req, timeout=2) as resp:  # noqa: S310
                return data if resp.status == 200 else None
        except urllib.error.HTTPError as exc:
            if exc.code == 404 and endpoint == "/api/session":
                continue
            return None
        except (OSError, ValueError, KeyError):
            return None
    return None


def _forget_state(pid: int) -> None:
    data = home_mod.leer_json(STATE_FILE, None)
    if isinstance(data, dict) and data.get("pid") == pid:
        (home_mod.carpeta() / STATE_FILE).unlink(missing_ok=True)


def _open_browser(url: str) -> None:
    threading.Timer(0.3, lambda: webbrowser.open(url)).start()


def _restart_panel(port: int, token: str, web_session: str) -> int:
    """Relaunch the panel on the active installed version reusing port, token, and web session."""
    launcher = panel_routes.herramienta.lanzador() if panel_routes.herramienta.instalada() else ""
    cmd = [sys.executable, launcher] if launcher else [sys.executable, str(Path(__file__).resolve().parents[3] / "uxyngraphar.py")]
    env = dict(os.environ, UXYNGRAPHAR_PANEL_TOKEN=token, UXYNGRAPHAR_PANEL_SESION=web_session)
    return subprocess.call([*cmd, "panel", "--no-abrir", "--puerto", str(port)], env=env)


def _reopen_panel(opened: dict, open_browser: bool, welcome: bool) -> int:
    try:
        url = url_with_code(opened, welcome)
    except (OSError, ValueError, KeyError):
        print("El panel est\u00e1 abierto pero no responde; ci\u00e9rralo con \u00abuxyngraphar panel --cerrar\u00bb.", file=sys.stderr)
        return 1
    print(f"El panel ya est\u00e1 abierto en {url}")
    if open_browser:
        webbrowser.open(url)
    return 0


def _detached_popen_kwargs() -> dict:
    """Popen kwargs so the panel survives terminal close (and avoids console window on Windows)."""
    if os.name != "nt":
        return {"start_new_session": True}
    return {"creationflags": 0x00000008 | 0x00000200}


def _pythonw() -> str:
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    return str(pythonw) if os.name == "nt" and pythonw.is_file() else sys.executable


def launch(port: int = 0, open_browser: bool = True, welcome: bool = False, keep_alive: bool = False, wait_seconds: float = 20) -> int:
    """Start the panel in a detached process and return as soon as it responds."""
    opened = running_panel()
    if opened:
        return _reopen_panel(opened, open_browser, welcome)
    cmd = [
        _pythonw(), str(Path(__file__).resolve().parents[3] / "uxyngraphar.py"),
        "panel", "--primer-plano", "--no-abrir", "--puerto", str(port),
    ] + (["--bienvenida"] if welcome else []) + (["--mantener"] if keep_alive else [])
    log_path = home_mod.carpeta() / "panel.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "ab") as out_fh:
        proc = subprocess.Popen(
            cmd, stdin=subprocess.DEVNULL, stdout=out_fh, stderr=subprocess.STDOUT,
            env=dict(os.environ, PYTHONIOENCODING="utf-8"), close_fds=True, **_detached_popen_kwargs(),
        )
    procs.LANZADOS[proc.pid] = proc
    deadline = time.time() + wait_seconds
    while time.time() < deadline:
        opened = running_panel()
        if opened and opened.get("pid") == proc.pid:
            url = url_with_code(opened, welcome)
            print(f"Panel uxyngraphar abierto en {url}")
            tail = "." if keep_alive else "; tambi\u00e9n se cierra solo si no queda ninguna pesta\u00f1a abierta."
            print("Sigue abierto aunque cierres esta terminal. Para cerrarlo: \u00abCerrar el panel\u00bb en el propio panel o `uxyngraphar panel --cerrar`" + tail)
            if open_browser:
                webbrowser.open(url)
            return 0
        if proc.poll() is not None:
            break
        time.sleep(0.2)
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(5)
    lines = log_path.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-10:]
    print("No pude abrir el panel." + ("\n" + "\n".join(lines) if lines else "") + f"\nRegistro: {log_path}", file=sys.stderr)
    return 1


def close_running(except_pid: int | None = None) -> dict | None:
    """Close the currently running panel if it is not this process. Return its state or None."""
    opened = running_panel()
    if not opened or opened.get("pid") == (except_pid or os.getpid()):
        return None
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{opened['puerto']}/api/cerrar", data=b"{}", method="POST",
            headers={"X-Uxyn-Token": opened["token"], "Content-Type": "application/json"},
        )
        urllib.request.urlopen(req, timeout=3).close()  # noqa: S310
    except OSError:
        pass
    for _ in range(20):
        if not is_alive(opened.get("pid")):
            break
        time.sleep(0.2)
    return opened


def serve(port: int = 0, open_browser: bool = True, welcome: bool = False, keep_alive: bool = False) -> int:
    opened = running_panel()
    if opened:
        return _reopen_panel(opened, open_browser, welcome)
    audit.ORIGEN["valor"] = "panel"
    server, token = create_server(
        port, os.environ.pop("UXYNGRAPHAR_PANEL_TOKEN", None), welcome,
        None if keep_alive else IDLE_TIMEOUT, os.environ.pop("UXYNGRAPHAR_PANEL_SESION", None),
    )
    actual_port = server.server_address[1]
    home_mod.escribir_json(STATE_FILE, {"puerto": actual_port, "token": token, "pid": os.getpid()}, privado=True)
    url = server.url
    idle_note = "" if keep_alive else "Se cierra solo si no queda ninguna pesta\u00f1a abierta."
    print(f"Panel uxyngraphar en {url}\nCtrl+C para cerrarlo (libera el puerto). {idle_note}", flush=True)
    if open_browser:
        _open_browser(url)
    panel_routes.sincronizar_en_fondo()
    if not os.environ.get("UXYNGRAPHAR_SIN_RESPALDO_AUTO"):
        __import__("respaldo_github").vigilar()
    server.watch()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        _forget_state(os.getpid())
    if server.reiniciar:
        return _restart_panel(actual_port, token, server.sesion_web)
    return 0


from .panel import is_alive, make_handler  # noqa: E402

# 1.x compatibility aliases
ESTADO, INACTIVIDAD, CODIGO_SEGUNDOS = STATE_FILE, IDLE_TIMEOUT, CODE_TTL
Servidor, panel_abierto = PanelServer, running_panel
_olvidar_estado, _abrir, _reiniciar, _reabrir = _forget_state, _open_browser, _restart_panel, _reopen_panel
_desacoplado, _python_sin_consola = _detached_popen_kwargs, _pythonw
manejador, vivo = make_handler, is_alive


def url_con_codigo(info: dict, bienvenida: bool = False) -> str:
    return url_with_code(info, welcome=bienvenida)


def crear_servidor(puerto: int = 0, token: str | None = None, bienvenida: bool = False,
                   inactividad: int | None = IDLE_TIMEOUT, sesion_web: str | None = None) -> tuple[PanelServer, str]:
    return create_server(puerto, token, bienvenida, inactividad, sesion_web)


def lanzar(puerto: int = 0, abrir: bool = True, bienvenida: bool = False, mantener: bool = False, espera: float = 20) -> int:
    return launch(puerto, abrir, bienvenida, mantener, espera)


def cerrar_abierto(excepto_pid: int | None = None) -> dict | None:
    return close_running(excepto_pid)


def servir(puerto: int = 0, abrir: bool = True, bienvenida: bool = False, mantener: bool = False) -> int:
    return serve(puerto, abrir, bienvenida, mantener)
