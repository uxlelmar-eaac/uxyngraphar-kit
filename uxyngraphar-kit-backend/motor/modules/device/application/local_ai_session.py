"""Interactive CLI login sessions and subscription catalog for local AI."""
from __future__ import annotations

import contextlib
import os
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
import webbrowser

from . import local_ai_base as _base
from .local_ai import NO_PERMITIDAS
from .local_ai_base import _snapshot_login

globals().update({k: v for k, v in vars(_base).items() if not k.startswith("__")})


def _ai_account_url() -> str:
    base_web = (os.environ.get("UXYNGRAPHAR_WEB") or "https://app.uxyngraphar.com").rstrip("/")
    return f"{base_web}/editor/cuenta/ia"


def subscriptions() -> dict:
    """Return local CLI subscriptions, install status, login commands, and notices."""
    return {
        "revisado": "2026-11-24",
        "url_cuenta_ia": _ai_account_url(),
        "disponibles": [
            {
                "proveedor": prov, "nombre": info["nombre"], "planes": info["planes"], "cli": info["cli"],
                "instalada": ejecutable(info["cli"]) is not None, "iniciar_sesion": info["iniciar"],
                "url_claves": info["url_claves"], "url_instalar": info["url_instalar"],
                "riesgo": info["riesgo"], "aviso": info["aviso"],
            }
            for prov, info in SUSCRIPCIONES.items()
        ],
        "web": [dict(item) for item in SUSCRIPCIONES_WEB],
        "no_permitidas": [{"id": k, "nombre": n, "motivo": m} for k, (n, m) in NO_PERMITIDAS.items()],
    }


def _terminate_process(proc: subprocess.Popen | None) -> None:
    if proc is None or proc.poll() is not None:
        return
    try:
        proc.terminate()
        proc.wait(timeout=2)
    except Exception:
        with contextlib.suppress(Exception):
            proc.kill()


def start_cli_login(provider: str, open_browser: bool = True) -> dict:
    """Launch official provider CLI login, capture auth URL/code, and optionally open browser."""
    if provider not in SUSCRIPCIONES:
        raise ValueError(f"proveedor desconocido: {provider}")
    info = SUSCRIPCIONES[provider]
    exe = ejecutable(info["cli"])
    if exe is None:
        raise IaNoDisponible(
            f"{info['nombre']}: no est\u00e1 instalada en este equipo "
            f"(\u00ab{info['cli']}\u00bb no aparece en el PATH ni dentro de su app de escritorio)"
        )
    cmd = [exe if arg == info["cli"] else arg for arg in info["orden_login"]]
    if os.name == "nt" and exe.lower().endswith((".cmd", ".bat")):
        cmd = ["cmd.exe", "/c", *cmd]
    work_dir = tempfile.mkdtemp(prefix="uxyngraphar-login-")
    session_id = uuid.uuid4().hex[:12]
    ready_event = threading.Event()
    session: dict = {
        "id": session_id, "proveedor": provider, "nombre": info["nombre"], "estado": "en_curso",
        "url": "", "codigo": "", "salida": [], "comando": info["iniciar"],
        "url_claves": info["url_claves"], "error": "", "proc": None,
        "carpeta": work_dir, "evento": ready_event,
    }
    with _BLOQUEO_LOGIN:
        for prev in list(_SESIONES_LOGIN.values()):
            if prev["proveedor"] == provider and prev["estado"] == "en_curso":
                prev["estado"] = "cancelado"
                _terminate_process(prev["proc"])
        _SESIONES_LOGIN[session_id] = session
    try:
        proc = subprocess.Popen(  # noqa: S603
            cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", bufsize=1, cwd=work_dir,
        )
    except OSError as exc:
        shutil.rmtree(work_dir, ignore_errors=True)
        with _BLOQUEO_LOGIN:
            session["estado"] = "error"
            session["error"] = str(exc)
        raise IaNoDisponible(f"{info['nombre']}: no se pudo iniciar sesi\u00f3n ({exc})") from None
    with _BLOQUEO_LOGIN:
        session["proc"] = proc

    def _watch() -> None:
        opened = False
        deadline = time.monotonic() + SEGUNDOS_LOGIN
        try:
            assert proc.stdout is not None
            for raw_line in proc.stdout:
                clean = _ANSI_RE.sub("", raw_line).strip()
                if not clean:
                    continue
                new_url = ""
                with _BLOQUEO_LOGIN:
                    session["salida"] = (session["salida"] + [clean])[-25:]
                    if not session["url"]:
                        match_url = _URL_RE.search(clean)
                        if match_url:
                            session["url"] = match_url.group(0).rstrip(".,;:")
                            new_url = session["url"]
                    if not session["codigo"]:
                        match_code = _CODIGO_RE.search(clean)
                        if match_code:
                            session["codigo"] = match_code.group(0)
                    if session["url"] or session["codigo"]:
                        ready_event.set()
                if new_url and open_browser and not opened:
                    opened = True
                    with contextlib.suppress(Exception):
                        webbrowser.open(new_url)
                if time.monotonic() > deadline:
                    _terminate_process(proc)
                    break
            rc = proc.wait(timeout=max(1.0, deadline - time.monotonic()))
        except Exception as exc:
            _terminate_process(proc)
            with _BLOQUEO_LOGIN:
                if session["estado"] == "en_curso":
                    session["estado"] = "error"
                    session["error"] = str(exc)
        else:
            with _BLOQUEO_LOGIN:
                if session["estado"] == "en_curso":
                    if rc == 0:
                        session["estado"] = "listo"
                    else:
                        session["estado"] = "error"
                        session["error"] = session["salida"][-1] if session["salida"] else f"c\u00f3digo {rc}"
        finally:
            if proc.stdout is not None:
                with contextlib.suppress(Exception):
                    proc.stdout.close()
            ready_event.set()
            shutil.rmtree(work_dir, ignore_errors=True)

    threading.Thread(target=_watch, daemon=True, name=f"login-{provider}").start()
    ready_event.wait(timeout=0.5)
    with _BLOQUEO_LOGIN:
        return _snapshot_login(session)


# 1.x compatibility aliases
_url_cuenta_ia, suscripciones, _terminar_proceso = _ai_account_url, subscriptions, _terminate_process


def iniciar_sesion_cli(proveedor: str, abrir_navegador: bool = True) -> dict:
    return start_cli_login(proveedor, open_browser=abrir_navegador)
