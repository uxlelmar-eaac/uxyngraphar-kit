"""Sesión CLI y cuenta IA local."""
from __future__ import annotations

import contextlib
import glob
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import webbrowser
import remoto
from .ia_local_estado import estado_sesion_cli, cancelar_sesion_cli, _plano, _cli, _mensajes, completar, sin_cercas, mejorar, mejorar_fragmento, revisar  # noqa: E402

from . import ia_local_base as _base
globals().update({k: v for k, v in vars(_base).items() if not k.startswith("__")})

def _url_cuenta_ia() -> str:
    base_web = (os.environ.get("UXYNGRAPHAR_WEB") or "https://app.uxyngraphar.com").rstrip("/")
    return f"{base_web}/editor/cuenta/ia"

def suscripciones() -> dict:
    """Suscripciones de este equipo: si su CLI está instalada, cómo iniciar sesión, enlaces de clave y avisos."""
    return {
        "revisado": "2026-11-24",
        "url_cuenta_ia": _url_cuenta_ia(),
        "disponibles": [{"proveedor": p, "nombre": s["nombre"], "planes": s["planes"], "cli": s["cli"],
                         "instalada": ejecutable(s["cli"]) is not None, "iniciar_sesion": s["iniciar"],
                         "url_claves": s["url_claves"], "url_instalar": s["url_instalar"],
                         "riesgo": s["riesgo"], "aviso": s["aviso"]} for p, s in SUSCRIPCIONES.items()],
        "web": [dict(w) for w in SUSCRIPCIONES_WEB],
        "no_permitidas": [{"id": k, "nombre": n, "motivo": m} for k, (n, m) in NO_PERMITIDAS.items()],
    }

def _snapshot_login(sesion: dict) -> dict:
    return {
        "id": sesion["id"],
        "proveedor": sesion["proveedor"],
        "nombre": sesion["nombre"],
        "estado": sesion["estado"],
        "url": sesion["url"],
        "codigo": sesion["codigo"],
        "salida": list(sesion["salida"]),
        "comando": sesion["comando"],
        "url_claves": sesion["url_claves"],
        "error": sesion["error"],
    }

def _terminar_proceso(proc: subprocess.Popen | None) -> None:
    if proc is None or proc.poll() is not None:
        return
    try:
        proc.terminate()
        proc.wait(timeout=2)
    except Exception:
        with contextlib.suppress(Exception):
            proc.kill()

def iniciar_sesion_cli(proveedor: str, abrir_navegador: bool = True) -> dict:
    """Lanza el inicio de sesión de la CLI oficial, captura el enlace/código y abre el navegador."""
    if proveedor not in SUSCRIPCIONES:
        raise ValueError(f"proveedor desconocido: {proveedor}")
    s = SUSCRIPCIONES[proveedor]
    exe = ejecutable(s["cli"])
    if exe is None:
        raise IaNoDisponible(f"{s['nombre']}: no está instalada en este equipo («{s['cli']}» no aparece en el PATH ni dentro de su app de escritorio)")
    orden = [exe if a == s["cli"] else a for a in s["orden_login"]]
    if os.name == "nt" and exe.lower().endswith((".cmd", ".bat")):
        orden = ["cmd.exe", "/c", *orden]
    carpeta = tempfile.mkdtemp(prefix="uxyngraphar-login-")
    sesion_id = uuid.uuid4().hex[:12]
    evento = threading.Event()
    sesion: dict = {
        "id": sesion_id,
        "proveedor": proveedor,
        "nombre": s["nombre"],
        "estado": "en_curso",
        "url": "",
        "codigo": "",
        "salida": [],
        "comando": s["iniciar"],
        "url_claves": s["url_claves"],
        "error": "",
        "proc": None,
        "carpeta": carpeta,
        "evento": evento,
    }
    with _BLOQUEO_LOGIN:
        for previa in list(_SESIONES_LOGIN.values()):
            if previa["proveedor"] == proveedor and previa["estado"] == "en_curso":
                previa["estado"] = "cancelado"
                _terminar_proceso(previa["proc"])
        _SESIONES_LOGIN[sesion_id] = sesion
    try:
        proc = subprocess.Popen(  # noqa: S603
            orden, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", bufsize=1, cwd=carpeta,
        )
    except OSError as e:
        shutil.rmtree(carpeta, ignore_errors=True)
        with _BLOQUEO_LOGIN:
            sesion["estado"] = "error"
            sesion["error"] = str(e)
        raise IaNoDisponible(f"{s['nombre']}: no se pudo iniciar sesión ({e})") from None
    with _BLOQUEO_LOGIN:
        sesion["proc"] = proc
    def _vigilar() -> None:
        abierto = False
        limite = time.monotonic() + SEGUNDOS_LOGIN
        try:
            assert proc.stdout is not None
            for cruda in proc.stdout:
                limpia = _ANSI_RE.sub("", cruda).strip()
                if not limpia:
                    continue
                url_nueva = ""
                with _BLOQUEO_LOGIN:
                    sesion["salida"] = (sesion["salida"] + [limpia])[-25:]
                    if not sesion["url"]:
                        m_url = _URL_RE.search(limpia)
                        if m_url:
                            sesion["url"] = m_url.group(0).rstrip(".,;:")
                            url_nueva = sesion["url"]
                    if not sesion["codigo"]:
                        m_cod = _CODIGO_RE.search(limpia)
                        if m_cod:
                            sesion["codigo"] = m_cod.group(0)
                    if sesion["url"] or sesion["codigo"]:
                        evento.set()
                if url_nueva and abrir_navegador and not abierto:
                    abierto = True
                    with contextlib.suppress(Exception):
                        webbrowser.open(url_nueva)
                if time.monotonic() > limite:
                    _terminar_proceso(proc)
                    break
            rc = proc.wait(timeout=max(1.0, limite - time.monotonic()))
        except Exception as e:
            _terminar_proceso(proc)
            with _BLOQUEO_LOGIN:
                if sesion["estado"] == "en_curso":
                    sesion["estado"] = "error"
                    sesion["error"] = str(e)
        else:
            with _BLOQUEO_LOGIN:
                if sesion["estado"] == "en_curso":
                    if rc == 0:
                        sesion["estado"] = "listo"
                    else:
                        sesion["estado"] = "error"
                        sesion["error"] = sesion["salida"][-1] if sesion["salida"] else f"código {rc}"
        finally:
            if proc.stdout is not None:
                with contextlib.suppress(Exception):
                    proc.stdout.close()
            evento.set()
            shutil.rmtree(carpeta, ignore_errors=True)
    threading.Thread(target=_vigilar, daemon=True, name=f"login-{proveedor}").start()
    evento.wait(timeout=0.5)
    with _BLOQUEO_LOGIN:
        return _snapshot_login(sesion)
