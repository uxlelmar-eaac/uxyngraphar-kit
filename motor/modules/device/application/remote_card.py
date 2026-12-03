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

# Circular controlado: remoto.py importa este módulo al final, cuando ya definió estas piezas.
from .remote import (  # noqa: E402
    SinServidor,
    NoEncontrado,
    _vivo,
)

# Lectura en vivo: el parche sobre el módulo canónico (o la fachada que escribe en él) se ve aquí.
servidor = _vivo("servidor")
cache = _vivo("cache")
_pedir = _vivo("_pedir")
_json = _vivo("_json")
indice = _vivo("indice")
resolver = _vivo("resolver")


def ficha(ref: str) -> dict:
    r = resolver(ref)
    try:
        return {**_json(f"/sistemas/{r['editor']}/{r['id']}"), "resuelta": r}
    except SinServidor:
        return {**next(s for s in indice()["sistemas"] if s["id"] == r["id"] and s["editor"] == r["editor"]), "resuelta": r}


def en_cache(editor: str, pid: str, version: str) -> Path | None:
    c = cache() / editor / pid / version
    return c / pid if (c / MARCA_COMPLETO).is_file() and (c / pid).is_dir() else None


def traer(ref: str) -> Path:
    """Descarga (si no está en la caché) la versión resuelta, comprueba su sha256, la valida y devuelve la carpeta
    construida `<cache>/<editor>/<id>/<version>/<id>/`."""
    r = resolver(ref)
    hecho = en_cache(r["editor"], r["id"], r["version"])
    if hecho and base.integro(base.comprobar_integridad(hecho)):
        return hecho
    destino = cache() / r["editor"] / r["id"] / r["version"]
    if destino.exists():
        import repo
        repo.borrar_arbol(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destino.parent, prefix=".descargando-") as tmp:
        zip_ = Path(tmp) / artefacto.nombre(r["id"], r["version"])
        with _pedir(f"/sistemas/{r['editor']}/{r['id']}/versiones/{r['version']}/descarga",
                    cabeceras={"Accept": "application/zip", **_autorizacion()}) as resp, open(zip_, "wb") as f:
            shutil.copyfileobj(resp, f)
        huella = artefacto.sha256_de(zip_)
        if r.get("sha256") and huella != r["sha256"]:
            raise artefacto.ArtefactoInvalido(f"{r['id']}@{r['version']}: sha256 distinto al del índice ({huella} ≠ {r['sha256']})")
        pid, m = artefacto.leer(zip_)
        if pid != r["id"] or m.get("version") != r["version"]:
            raise artefacto.ArtefactoInvalido(f"el artefacto trae {pid}@{m.get('version')} y se pidió {r['id']}@{r['version']}")
        carpeta = artefacto.desempaquetar(zip_, Path(tmp) / "x")
        final = Path(tmp) / "final"
        final.mkdir()
        carpeta.rename(final / pid)
        (final / MARCA_COMPLETO).write_text(json.dumps({"sha256": huella, "editor": r["editor"]}) + "\n", encoding="utf-8")
        final.rename(destino)
    import repo
    repo.solo_lectura(destino / r["id"])
    return destino / r["id"]


def _biblioteca_guardada() -> dict:
    try:
        datos = json.loads((cache() / ARCHIVO_BIBLIOTECA).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(datos, dict) or not isinstance(datos.get("sistemas"), list):
        return {}
    try:
        actual = servidor()
    except SinServidor:
        actual = None
    # La biblioteca de otro servidor no vale para este.
    return datos if not actual or datos.get("_servidor") in (None, actual) else {}


def _sistemas_biblioteca() -> list[dict]:
    """Lo de la biblioteca guardada con forma de índice ({editor, id, titulo, versiones: [...]}), sin usar la red."""
    salida = []
    for b in _biblioteca_guardada().get("sistemas", []):
        if not isinstance(b, dict) or not REFERENCIA.match(f"{b.get('editor')}/{b.get('id')}"):
            continue
        versiones = [{"version": b["version"], "sha256": b.get("sha256") or "", "tamano": b.get("tamano") or 0,
                      "motor": b.get("motor") or ">=0.0", "retirada": False}] if b.get("version") else []
        salida.append({"editor": b["editor"], "id": b["id"], "titulo": b.get("titulo", ""), "versiones": versiones,
                       "origen": b.get("origen"), "de_pago": bool(b.get("de_pago")), "privado": bool(b.get("privado"))})
    return salida


def _con_biblioteca(publicos: list[dict]) -> list[dict]:
    """El índice público más lo de la biblioteca que no aparece en él (lo de pago y lo privado)."""
    vistos = {(s.get("editor"), s.get("id")) for s in publicos}
    return [*publicos, *(s for s in _sistemas_biblioteca() if (s["editor"], s["id"]) not in vistos)]


def biblioteca(refrescar: bool = True) -> dict:
    """Pide `/me/biblioteca` con la sesión (304 si no cambió). Sin red devuelve la guardada; sin sesión, lanza
    PermissionError. {"sistemas": [{editor, id, titulo, version, sha256, tamano, motor, origen, de_pago, privado}]}"""
    guardada = _biblioteca_guardada()
    if not refrescar and guardada:
        return guardada
    if not token():
        raise PermissionError("sin sesión: uxyngraphar iniciar-sesion")
    cabeceras = {**_autorizacion()}
    if guardada.get("_etag") and guardada.get("_servidor") == servidor():
        cabeceras["If-None-Match"] = guardada["_etag"]
    try:
        with _pedir("/me/biblioteca", cabeceras=cabeceras) as r:
            if getattr(r, "code", 200) == 304:
                datos = guardada
            else:
                datos = json.loads(r.read().decode("utf-8"))
                if not isinstance(datos, dict) or not isinstance(datos.get("sistemas"), list):
                    raise SinServidor("el servidor devolvió una biblioteca inválida")
                datos["_etag"] = r.headers.get("ETag", "")
    except SinServidor:
        if guardada:
            return guardada
        raise
    datos.update(_recibido=time.time(), _servidor=servidor(), _usuario=sesion().get("usuario"))
    cache().mkdir(parents=True, exist_ok=True)
    (cache() / ARCHIVO_BIBLIOTECA).write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    return datos


def olvidar_biblioteca() -> bool:
    ruta = cache() / ARCHIVO_BIBLIOTECA
    if ruta.is_file():
        ruta.unlink()
        return True
    return False


def sincronizar(avisar=None) -> dict:
    """Trae a la caché todo lo de la biblioteca (comprobando cada sha256). Nunca toca los repos: las
    actualizaciones se aplican por repo cuando la persona decide. {"total", "descargados", "al_dia", "omitidos", "fallidos"}"""
    datos = biblioteca(refrescar=True)
    salida = {"total": 0, "descargados": [], "al_dia": [], "omitidos": [], "fallidos": []}
    for b in datos.get("sistemas", []):
        if not isinstance(b, dict):
            continue
        ref = f"{b.get('editor')}/{b.get('id')}"
        salida["total"] += 1
        if not b.get("version") or not b.get("sha256"):
            salida["omitidos"].append({"ref": ref, "motivo": "sin versión publicada"})
            continue
        if not esp.motor_compatible(b.get("motor") or ">=0.0"):
            salida["omitidos"].append({"ref": ref, "motivo": f"requiere motor {b['motor']}"})
            continue
        if en_cache(b["editor"], b["id"], b["version"]):
            salida["al_dia"].append(ref)
            continue
        try:
            traer(f"{ref}@{b['version']}")
            salida["descargados"].append(f"{ref}@{b['version']}")
            if avisar:
                avisar(f"{ref}@{b['version']}")
        except (SinServidor, NoEncontrado, PermissionError, artefacto.ArtefactoInvalido, OSError, ValueError) as e:
            salida["fallidos"].append({"ref": ref, "error": str(e)})
    return salida


def limpiar_cache() -> int:
    """Borra los sistemas traídos y el índice guardado; devuelve cuántas versiones había."""
    c = cache()
    if not c.is_dir():
        return 0
    n = len(list(c.glob(f"*/*/*/{MARCA_COMPLETO}")))
    import repo
    repo.borrar_arbol(c)
    return n


class SesionRechazada(PermissionError):
    """La persona rechazó el código o caducó antes de aprobarlo."""


def sesion() -> dict:
    datos = casa.leer_json(ARCHIVO_SESION, {})
    if not isinstance(datos, dict) or not datos.get("token"):
        return {}
    datos.setdefault("tipo", "sesion" if str(datos["token"]).startswith(PREFIJO_SESION) else "publicacion")
    return datos


def token() -> str | None:
    if os.environ.get("UXYNGRAPHAR_TOKEN"):
        return os.environ["UXYNGRAPHAR_TOKEN"]
    datos = sesion()
    if not datos:
        return None
    try:
        actual = servidor()
    except SinServidor:
        actual = None
    # Una credencial guardada para otro servidor no se envía a este.
    if datos.get("servidor") and actual and datos["servidor"] != actual:
        return None
    return datos.get("token")


def _autorizacion() -> dict:
    clave = token()
    return {"Authorization": f"Bearer {clave}"} if clave else {}


def guardar_token(valor: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9._~+/=-]{16,512}", valor or ""):
        raise ValueError("token de publicación con formato inválido")
    tipo = "sesion" if valor.startswith(PREFIJO_SESION) else "publicacion"
    return casa.escribir_json(ARCHIVO_SESION, {"tipo": tipo, "token": valor, "servidor": servidor()}, privado=True)


def borrar_token() -> bool:
    ruta = casa.carpeta() / ARCHIVO_SESION
    if ruta.is_file():
        ruta.unlink()
        return True
    return False


def _pedir_json(ruta: str, cuerpo: dict | None = None, metodo: str = "POST", con_sesion: bool = False,
                segundos: float = SEGUNDOS_RED) -> tuple[int, dict]:
    """Como `_pedir`, pero devuelve (código HTTP, JSON) también en 4xx: el flujo de dispositivo usa 428/403/410."""
    cabeceras = {"Content-Type": "application/json", **(_autorizacion() if con_sesion else {})}
    datos = json.dumps(cuerpo or {}).encode() if metodo in ("POST", "PUT", "PATCH") else None
    url = servidor()
    if not url:
        raise SinServidor("sin red (UXYNGRAPHAR_SIN_RED)")
    pedido = urllib.request.Request(url + ruta, data=datos, method=metodo,  # noqa: S310 - servidor https configurado
                                    headers={"User-Agent": f"uxyngraphar/{esp.VERSION_MOTOR}", "Accept": "application/json", **cabeceras})
    try:
        with urllib.request.urlopen(pedido, timeout=segundos) as r:  # noqa: S310 - servidor https configurado
            texto = r.read().decode("utf-8")
            return r.status, (json.loads(texto) if texto.strip() else {})
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8") or "{}")
        except (ValueError, OSError):
            return e.code, {}
        finally:
            e.close()
    except (urllib.error.URLError, OSError) as e:
        raise SinServidor(f"{url}: no responde ({getattr(e, 'reason', e)})") from None


def _mensaje(cuerpo: dict, por_defecto: str) -> str:
    m = cuerpo.get("message") or cuerpo.get("error") or por_defecto
    return "; ".join(m) if isinstance(m, list) else str(m)


def nombre_equipo() -> str:
    import platform
    import socket
    nombre = socket.gethostname().split(".")[0] or "equipo"
    return f"{nombre} ({platform.system() or 'sistema'})"[:80]


def pedir_codigo(equipo: str | None = None) -> dict:
    """Paso 1 del inicio de sesión: {codigo_dispositivo, codigo_usuario, url, url_completa, intervalo, caduca_en}."""
    codigo, cuerpo = _pedir_json("/dispositivo/codigo", {"equipo": equipo or nombre_equipo()})
    if codigo not in {200, 201}:
        raise SinServidor(_mensaje(cuerpo, f"no se pudo iniciar sesión (HTTP {codigo})"))
    if not cuerpo.get("codigo_dispositivo") or not cuerpo.get("codigo_usuario"):
        raise SinServidor("el servidor devolvió una respuesta inesperada")
    return cuerpo

from .remote import PREFIJO_SESION  # noqa: E402

