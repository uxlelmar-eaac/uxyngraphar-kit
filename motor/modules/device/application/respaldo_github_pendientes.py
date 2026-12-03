"""Respaldo en GitHub de tus sistemas de gobernanza y tus flujos guardados (Conexiones › GitHub).

Hay un respaldo **general** (todos tus sistemas del catálogo local en `sistemas/<id>/` y tus flujos en `flujos/<id>.json`)
y, si quieres, uno **propio** para cualquier sistema: su repositorio y su token, solo para él (el sistema va en la raíz
de ese repositorio y deja de ir en el general). Quitar el propio vuelve a usar el general.

- El token se guarda en `github.json` de la carpeta de uxyngraphar, privado (0600 en una carpeta 0700), como la sesión del
  kit. Nunca se devuelve: el panel y la CLI solo enseñan sus 4 últimos caracteres.
- Cada respaldo es UN commit por la API de GitHub (sin git instalado). Solo sube lo que cambió; si nada cambió, no hay
  commit. Los archivos que dejaron de existir se borran del repositorio, pero solo los que subió uxyngraphar (los
  apunta en `.uxyngraphar-respaldo.json`); lo demás del repositorio no se toca.
- Nunca sube secretos: se omiten `.env`, llaves y archivos con algo que parece un token o una clave privada.
- Repositorios públicos y privados por igual. GitHub responde 404 cuando el token no ve un repositorio privado: entonces
  se pregunta quién es el token para decir qué falta (marcar el repositorio, «Contents: Read and write», token clásico
  sin «repo», organización o SSO). «Probar conexión» comprueba de verdad que el token escribe, sin dejar nada.
- `url_token()`: la página de GitHub para crear el token con todo puesto salvo el repositorio (GitHub no lo permite).
- Frecuencia: «cambio» (poco después de cada cambio), «diaria», «semanal» o «manual» (solo con «Respaldar ahora»).
  Lo programado se hace mientras el panel está abierto y al usar la CLI (en segundo plano, sin hacerte esperar).
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import casa

ARCHIVO = "github.json"           # configuración (privado: lleva tokens)
ESTADO = "github-estado.json"     # último resultado de cada destino (sin secretos)
CERROJO = "github.lock"
MANIFIESTO = ".uxyngraphar-respaldo.json"
LEEME = "LEEME-UXYNGRAPHAR.md"
GENERAL = "general"
FRECUENCIAS = {"cambio": "Tras cada cambio", "diaria": "Una vez al día", "semanal": "Una vez a la semana",
               "manual": "Solo cuando pulse «Respaldar ahora»"}
ESPERA_CAMBIO = 60            # segundos tras un cambio antes de respaldar (agrupa cambios seguidos)
ESPERA_TRAS_ERROR = 15 * 60
PERIODO = {"diaria": 24 * 3600, "semanal": 7 * 24 * 3600}
URL_REPO = re.compile(r"^(?:https?://)?(?:www\.)?(?:git@)?github\.com[/:]([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$")
IGNORAR_NOMBRES = re.compile(r"^(\.env(\..*)?|.*\.(pem|key|p12|pfx|keystore)|id_(rsa|ed25519|ecdsa|dsa)(\.pub)?|"
                             r"credenciales.*|credentials.*|secrets?\..*|\.npmrc|\.pypirc|sesion\.json)$", re.IGNORECASE)
IGNORAR_CARPETAS = {"__pycache__", ".git", "node_modules", ".venv", "venv"}
SECRETO = re.compile(r"(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|uxk_[A-Za-z0-9_-]{16,}|"
                     r"uxp_[A-Za-z0-9_-]{16,}|sk-(?:ant-|proj-)?[A-Za-z0-9_-]{24,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,}|"
                     r"-----BEGIN [A-Z ]*PRIVATE KEY-----)")
MAX_ARCHIVO = 5 * 1024 * 1024

def pendientes(ahora: float | None = None) -> list[str]:
    """Destinos a los que les toca respaldo según su frecuencia (sin red; barato)."""
    ahora = time.time() if ahora is None else ahora
    datos, estado = _leer(), _estado()
    destinos = ([GENERAL] if datos[GENERAL] else []) + list(datos["sistemas"])
    salida = []
    for destino in destinos:
        cfg = datos[GENERAL] if destino == GENERAL else datos["sistemas"][destino]
        frecuencia = cfg.get("frecuencia", "manual")
        if frecuencia == "manual":
            continue
        e = estado.get(_clave(destino)) or {}
        intento, ok = _segundos(e.get("intento")), _segundos(e.get("ultimo_ok"))
        if e.get("resultado") == "error" and intento and ahora - intento < ESPERA_TRAS_ERROR:
            continue
        try:
            cambio = huella(destino) != e.get("huella")
        except (ValueError, FileNotFoundError, OSError):
            continue
        if not cambio:
            continue
        if frecuencia == "cambio":
            if not intento or ahora - intento >= ESPERA_CAMBIO:
                salida.append(destino)
        elif not ok or ahora - ok >= PERIODO[frecuencia]:
            salida.append(destino)
    return salida


def _cerrojo() -> Path | None:
    ruta = casa.privada() / CERROJO
    try:
        if ruta.exists() and time.time() - ruta.stat().st_mtime > 600:
            ruta.unlink(missing_ok=True)   # un respaldo que murió a medias
        fd = os.open(ruta, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        return ruta
    except OSError:
        return None


def si_toca(motivo: str = "programado") -> list[dict]:
    """Hace los respaldos pendientes (uno a la vez en este equipo). Nunca lanza: devuelve el resultado de cada uno."""
    destinos = pendientes()
    if not destinos:
        return []
    cerrojo = _cerrojo()
    if not cerrojo:
        return []
    salida = []
    try:
        for destino in destinos:
            try:
                r = respaldar(destino, motivo)
                salida.append({"destino": destino, "ok": True, "commit": r["commit"]})
            except (ErrorGitHub, ValueError, FileNotFoundError, OSError) as e:
                salida.append({"destino": destino, "ok": False, "error": casa.mensaje_de_error(e)})
    finally:
        cerrojo.unlink(missing_ok=True)
    return salida


def lanzar_en_fondo() -> bool:
    """Si toca algún respaldo, lo hace en otro proceso (la CLI no espera). False si no tocaba o no se pudo lanzar."""
    if os.environ.get("UXYNGRAPHAR_SIN_RESPALDO_AUTO"):
        return False
    try:
        if not pendientes():
            return False
    except (OSError, ValueError):
        return False
    orden = [sys.executable, str(Path(__file__).resolve().parents[3] / "uxyngraphar.py"), "respaldo", "si-toca"]
    opciones: dict = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "close_fds": True}
    if os.name == "nt":
        opciones["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        opciones["start_new_session"] = True
    try:
        subprocess.Popen(orden, **opciones)  # noqa: S603 - el propio kit con argumentos fijos
    except OSError:
        return False
    return True


def vigilar(intervalo: int = 60) -> None:
    """Mientras el panel está abierto: cada `intervalo` segundos hace los respaldos que tocan (hilo en segundo plano)."""
    import threading

    def bucle() -> None:
        while True:
            time.sleep(intervalo)
            try:
                si_toca()
            except Exception:  # noqa: BLE001, S110 - un fallo del respaldo nunca tumba el panel; queda en su estado
                pass

    threading.Thread(target=bucle, daemon=True, name="uxy-respaldo-github").start()

from .respaldo_github import (  # noqa: E402
    ErrorGitHub,
    GENERAL,
    ESPERA_CAMBIO,
    ESPERA_TRAS_ERROR,
    PERIODO,
    _leer,
    _estado,
    _clave,
)
from .respaldo_github_sin import huella, respaldar, _segundos  # noqa: E402

