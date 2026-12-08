"""Device session auth and artifact publishing calls against the remote server."""
from __future__ import annotations

import json
import time
from pathlib import Path

import artefacto as artifact
import kit_home as home_mod

from .remote import (  # noqa: E402
    ARCHIVO_SESION,
    SEGUNDOS_POR_DEFECTO_CODIGO,
    SesionRechazada,
    SinServidor,
    _vivo,
)

servidor = _vivo("servidor")
borrar_token = _vivo("borrar_token")
nombre_equipo = _vivo("nombre_equipo")
olvidar_biblioteca = _vivo("olvidar_biblioteca")
pedir_codigo = _vivo("pedir_codigo")
sesion = _vivo("sesion")
token = _vivo("token")
_mensaje = _vivo("_mensaje")
_pedir = _vivo("_pedir")
_pedir_json = _vivo("_pedir_json")


def poll_device_code(device_code: str) -> dict:
    """Poll device auth approval once; persist session in sesion.json on approval."""
    status, body = _pedir_json("/dispositivo/token", {"codigo_dispositivo": device_code})
    state = body.get("estado") or {428: "pendiente", 429: "lento", 403: "denegado", 410: "caducado"}.get(status, "")
    if status == 200 and body.get("token"):
        home_mod.escribir_json(
            ARCHIVO_SESION,
            {"tipo": "sesion", "token": body["token"], "servidor": servidor(),
             "usuario": body.get("usuario"), "equipo": nombre_equipo()},
            privado=True,
        )
        return {"estado": "aprobado", "usuario": body.get("usuario")}
    if not state:
        raise SinServidor(_mensaje(body, f"respuesta inesperada del servidor (HTTP {status})"))
    return {"estado": state}


def login(device_name: str | None = None, notify=None, sleep_fn=time.sleep) -> dict:
    """Run full device auth flow: request code, notify user, poll until approved or expired."""
    data = pedir_codigo(device_name)
    if notify:
        notify(data)
    interval = max(1, int(data.get("intervalo") or 5))
    deadline = time.time() + int(data.get("caduca_en") or SEGUNDOS_POR_DEFECTO_CODIGO)
    while time.time() < deadline:
        sleep_fn(interval)
        res = poll_device_code(data["codigo_dispositivo"])
        if res["estado"] == "aprobado":
            return res
        if res["estado"] == "lento":
            interval += 5
        elif res["estado"] == "denegado":
            raise SesionRechazada("se rechaz\u00f3 la conexi\u00f3n de este equipo")
        elif res["estado"] == "caducado":
            break
    raise SesionRechazada("el c\u00f3digo caduc\u00f3 sin aprobarse; vuelve a ejecutar \u00abuxyngraphar iniciar-sesion\u00bb")


def who_am_i() -> dict:
    """Fetch current authenticated user info; raise PermissionError if missing or invalid."""
    if not token():
        raise PermissionError("sin sesi\u00f3n: uxyngraphar iniciar-sesion")
    status, body = _pedir_json("/dispositivo/sesion", metodo="GET", con_sesion=True)
    if status == 401:
        raise PermissionError("la sesi\u00f3n caduc\u00f3 o se revoc\u00f3: uxyngraphar iniciar-sesion")
    if status != 200:
        raise SinServidor(_mensaje(body, f"HTTP {status}"))
    return body


def logout() -> dict:
    """Revoke remote device session if reachable and clear local session and library cache."""
    data = sesion()
    revoked = False
    if data.get("tipo") == "sesion" and token():
        try:
            status, _ = _pedir_json("/dispositivo/sesion", metodo="DELETE", con_sesion=True)
            revoked = status in (200, 204)
        except SinServidor:
            revoked = False
    olvidar_biblioteca()
    return {"revocada": revoked, "borrada": borrar_token()}


def publish_artifact(zip_path: Path, auth_token: str | None = None) -> dict:
    """Upload a verified artifact zip (POST /sistemas/publicar) and return server response."""
    secret = auth_token or token()
    if not secret:
        raise PermissionError("sin sesi\u00f3n: uxyngraphar iniciar-sesion (en CI: UXYNGRAPHAR_TOKEN con un token de automatizaci\u00f3n)")
    artifact.leer(Path(zip_path))
    raw = Path(zip_path).read_bytes()
    headers = {
        "Content-Type": "application/zip",
        "Authorization": f"Bearer {secret}",
        "X-Uxyn-Sha256": artifact.sha256_de(Path(zip_path)),
    }
    with _pedir("/sistemas/publicar", datos=raw, metodo="POST", cabeceras=headers) as resp:
        return json.loads(resp.read().decode("utf-8"))


# 1.x compatibility aliases
artefacto, casa = artifact, home_mod
consultar_codigo, quien_soy, cerrar_sesion = poll_device_code, who_am_i, logout


def iniciar_sesion(equipo: str | None = None, avisar=None, esperar=time.sleep) -> dict:
    return login(device_name=equipo, notify=avisar, sleep_fn=esperar)


def publicar(zip_: Path, token_: str | None = None) -> dict:
    return publish_artifact(zip_, auth_token=token_)
