"""Cliente del servidor de sistemas de gobernanza (`/v1/sistemas`): índice, búsqueda, descarga y publicación.

Servidor: `UXYNGRAPHAR_SERVIDOR`, si no la clave «servidor» de `casa.json`, si no SERVIDOR_POR_DEFECTO.
`UXYNGRAPHAR_SIN_RED=1` lo apaga (las pruebas y los equipos sin red trabajan solo con el catálogo local).

Caché en la casa (`~/.uxyngraphar/sistemas-de-gobernanza/`):
  indice.json                                   último índice recibido (+ etag y hora), sirve sin red
  biblioteca.json                               tu biblioteca (lo adquirido y lo propio, ADR 0012), sirve sin red
  <editor>/<id>/<version>/<id>/                 sistemas traídos, ya construidos y en solo lectura
Solo la biblioteca estándar (ADR 0001): urllib, json, hashlib.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import artefacto
import casa
import especificacion as esp

base = esp.base

SERVIDOR_POR_DEFECTO = "https://api.uxyngraphar.com/v1"
CARPETA_CACHE = "sistemas-de-gobernanza"
ARCHIVO_INDICE = "indice.json"
ARCHIVO_BIBLIOTECA = "biblioteca.json"
ARCHIVO_SESION = "sesion.json"
VIGENCIA_INDICE = 600          # segundos antes de volver a preguntar por el índice
SEGUNDOS_RED = 15
SEGUNDOS_INDICE = 5            # el índice se consulta al listar proyectos: sin red no debe frenar
PAUSA_TRAS_FALLO = 60          # tras un fallo de red no se vuelve a intentar en este proceso durante este tiempo
MARCA_COMPLETO = ".completo"
REFERENCIA = re.compile(r"^(?:(?P<editor>[a-z0-9]+(?:-[a-z0-9]+)*)/)?(?P<id>[a-z0-9]+(?:-[a-z0-9]+)*)(?:@(?P<version>\d+\.\d+\.\d+))?$")

def consultar_codigo(codigo_dispositivo: str) -> dict:
    """Paso 2 (una consulta): {"estado": pendiente|lento|denegado|caducado|aprobado, …}. Si se aprobó, guarda la sesión."""
    codigo, cuerpo = _pedir_json("/dispositivo/token", {"codigo_dispositivo": codigo_dispositivo})
    estado = cuerpo.get("estado") or {428: "pendiente", 429: "lento", 403: "denegado", 410: "caducado"}.get(codigo, "")
    if codigo == 200 and cuerpo.get("token"):
        casa.escribir_json(ARCHIVO_SESION, {"tipo": "sesion", "token": cuerpo["token"], "servidor": servidor(),
                                            "usuario": cuerpo.get("usuario"), "equipo": nombre_equipo()}, privado=True)
        return {"estado": "aprobado", "usuario": cuerpo.get("usuario")}
    if not estado:
        raise SinServidor(_mensaje(cuerpo, f"respuesta inesperada del servidor (HTTP {codigo})"))
    return {"estado": estado}


def iniciar_sesion(equipo: str | None = None, avisar=None, esperar=time.sleep) -> dict:
    """Flujo de dispositivo completo: pide el código, llama a `avisar(datos)` para mostrarlo y espera la aprobación.
    Devuelve {"usuario"}; lanza SesionRechazada si se rechaza o caduca."""
    datos = pedir_codigo(equipo)
    if avisar:
        avisar(datos)
    intervalo = max(1, int(datos.get("intervalo") or 5))
    limite = time.time() + int(datos.get("caduca_en") or SEGUNDOS_POR_DEFECTO_CODIGO)
    while time.time() < limite:
        esperar(intervalo)
        r = consultar_codigo(datos["codigo_dispositivo"])
        if r["estado"] == "aprobado":
            return r
        if r["estado"] == "lento":
            intervalo += 5
        elif r["estado"] == "denegado":
            raise SesionRechazada("se rechazó la conexión de este equipo")
        elif r["estado"] == "caducado":
            break
    raise SesionRechazada("el código caducó sin aprobarse; vuelve a ejecutar «uxyngraphar iniciar-sesion»")


def quien_soy() -> dict:
    """{"usuario", "nombre", "email", "equipo", "conectado"} de la sesión del kit (lanza PermissionError si no vale)."""
    if not token():
        raise PermissionError("sin sesión: uxyngraphar iniciar-sesion")
    codigo, cuerpo = _pedir_json("/dispositivo/sesion", metodo="GET", con_sesion=True)
    if codigo == 401:
        raise PermissionError("la sesión caducó o se revocó: uxyngraphar iniciar-sesion")
    if codigo != 200:
        raise SinServidor(_mensaje(cuerpo, f"HTTP {codigo}"))
    return cuerpo


def cerrar_sesion() -> dict:
    """Revoca la sesión en el servidor (si hay red y es una sesión del kit) y borra la local."""
    datos = sesion()
    revocada = False
    if datos.get("tipo") == "sesion" and token():
        try:
            codigo, _ = _pedir_json("/dispositivo/sesion", metodo="DELETE", con_sesion=True)
            revocada = codigo in (200, 204)
        except SinServidor:
            revocada = False
    olvidar_biblioteca()
    return {"revocada": revocada, "borrada": borrar_token()}


def publicar(zip_: Path, token_: str | None = None) -> dict:
    """Sube un artefacto (POST /sistemas/publicar, cuerpo application/zip). Devuelve la versión creada."""
    clave = token_ or token()
    if not clave:
        raise PermissionError("sin sesión: uxyngraphar iniciar-sesion (en CI: UXYNGRAPHAR_TOKEN con un token de automatización)")
    artefacto.leer(Path(zip_))
    datos = Path(zip_).read_bytes()
    with _pedir("/sistemas/publicar", datos=datos, metodo="POST",
                cabeceras={"Content-Type": "application/zip", "Authorization": f"Bearer {clave}",
                           "X-Uxyn-Sha256": artefacto.sha256_de(Path(zip_))}) as r:
        return json.loads(r.read().decode("utf-8"))

from .remoto import (  # noqa: E402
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

