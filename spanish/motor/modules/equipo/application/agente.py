"""Agente del Creador desde el panel del kit: el mismo «uxyn» del servidor (protocolo creacion-agente).

uxyn vive en el servidor y trabaja sobre los borradores web de tu cuenta. Para que vea el sistema que tienes abierto
en el panel, antes de cada turno el panel sube ese sistema a su borrador (lo crea si no existe). Lo que uxyn cambia
queda como **propuesta**: la revisas aquí, puedes corregirla, aceptas o rechazas cada archivo y, al aceptar, se trae
el borrador a este equipo. Nada se escribe sin que la persona lo acepte. Las conversaciones se guardan en el servidor.
"""
from __future__ import annotations
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import remoto
SEGUNDOS_TURNO = 300
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PROGRESO = re.compile(r"^[A-Za-z0-9-]{8,64}$")
MAX_ADJUNTOS = 80
MAX_CARACTERES_ADJUNTO = 100_000
MAX_CARACTERES_ADJUNTOS = 200_000
class AgenteNoDisponible(remoto.SinServidor):
    """El servidor no responde o rechazó la petición."""
class AgenteError(AgenteNoDisponible):
    """El servidor explicó por qué no pudo hacer el turno (contrato uxyn 2). `codigo`: SIN_IA, LIMITE, PROVEEDOR,
    SOLICITUD o INTERNO; el panel lo devuelve como `uxyn_<codigo>` para que la interfaz ofrezca la salida adecuada."""

    def __init__(self, codigo: str, mensaje: str):
        super().__init__(mensaje)
        self.codigo = codigo if codigo in CODIGOS_ERROR else "INTERNO"
class _SinStream(Exception):
    """No hay turno en vivo (SSE): se usa el turno clásico con sondeo del progreso. `para_siempre`: el servidor no lo
    ofrece (404/405 u otra respuesta), así que no se vuelve a intentar en esta sesión del panel; sin conexión, sí."""

    def __init__(self, para_siempre: bool = True):
        super().__init__()
        self.para_siempre = para_siempre
CONTRATO = 2
CODIGOS_ERROR = ("SIN_IA", "LIMITE", "PROVEEDOR", "SOLICITUD", "INTERNO")
_PROGRESO_LOCAL: dict[str, dict] = {}
_CANDADO = threading.Lock()
_SEGUNDOS_PROGRESO_LOCAL = 900
_ESTADO = {"sin_stream": bool(os.environ.get("UXYNGRAPHAR_UXYN_SIN_STREAM"))}
def _slug(valor: str) -> str:
    if not isinstance(valor, str) or not SLUG.match(valor) or len(valor) > 80:
        raise ValueError("borrador: identificador no válido")
    return valor
def _respuesta(codigo: int, cuerpo: dict, que: str) -> dict:
    if codigo == 401:
        raise PermissionError(remoto._mensaje(cuerpo, "sin sesión: inicia sesión en «Herramienta y ajustes»"))
    if codigo >= 400:
        raise AgenteNoDisponible(remoto._mensaje(cuerpo, f"{que}: el servidor respondió HTTP {codigo}"))
    return cuerpo
def info() -> dict:
    codigo, r = remoto._pedir_json("/me/agente", metodo="GET", con_sesion=True)
    return _respuesta(codigo, r, "agente")
def _adjuntos(lista) -> list[dict]:
    """Valida los archivos de referencia: [{nombre, contenido}] de texto y dentro de los límites."""
    if not lista:
        return []
    if not isinstance(lista, list):
        raise ValueError("adjuntos: se esperaba una lista")
    if len(lista) > MAX_ADJUNTOS:
        raise ValueError(f"demasiados archivos adjuntos (máximo {MAX_ADJUNTOS})")
    salida, total = [], 0
    for a in lista:
        if not isinstance(a, dict):
            raise ValueError("adjuntos: cada archivo es {nombre, contenido}")
        nombre = str(a.get("nombre") or "").strip()[:200]
        contenido = a.get("contenido")
        if not nombre or not isinstance(contenido, str):
            raise ValueError("adjuntos: cada archivo necesita nombre y contenido de texto")
        if len(contenido) > MAX_CARACTERES_ADJUNTO:
            raise ValueError(f"«{nombre}» es demasiado grande (máximo {MAX_CARACTERES_ADJUNTO // 1000} mil caracteres)")
        total += len(contenido)
        salida.append({"nombre": nombre, "contenido": contenido})
    if total > MAX_CARACTERES_ADJUNTOS:
        raise ValueError(f"los adjuntos son demasiado grandes (máximo {MAX_CARACTERES_ADJUNTOS // 1000} mil caracteres en total)")
    return salida
def conversaciones(borrador: str | None = None) -> list[dict]:
    """Lista de conversaciones con uxyn: [{id, titulo, borrador, actualizada}]."""
    ruta = "/me/agente/conversaciones"
    if borrador:
        ruta += f"?borrador={urllib.parse.quote(_slug(borrador))}"
    codigo, r = remoto._pedir_json(ruta, metodo="GET", con_sesion=True)
    _respuesta(codigo, r if isinstance(r, dict) else {}, "conversaciones")
    return r if isinstance(r, list) else []
def conversacion(id_conversacion: int) -> dict:
    """Una conversación con uxyn: {id, borrador, mensajes: [{rol, texto, acciones?, adjuntos?}]}."""
    codigo, r = remoto._pedir_json(f"/me/agente/conversaciones/{int(id_conversacion)}", metodo="GET", con_sesion=True)
    return _respuesta(codigo, r, "conversación")
def borrar_conversacion(id_conversacion: int) -> None:
    codigo, r = remoto._pedir_json(
        f"/me/agente/conversaciones/{int(id_conversacion)}",
        metodo="DELETE",
        con_sesion=True,
    )
    if codigo not in (200, 204):
        _respuesta(codigo, r if isinstance(r, dict) else {}, "borrar conversación")
def _progreso(valor) -> str:
    if not isinstance(valor, str) or not PROGRESO.match(valor):
        raise ValueError("progreso: identificador no válido")
    return valor
def _anotar_evento(id_progreso: str | None, evento: dict) -> None:
    """Guarda en memoria lo que cuenta un evento `fase`/`paso` del turno en vivo."""
    if not id_progreso or not isinstance(evento, dict):
        return
    ahora = time.time()
    with _CANDADO:
        for clave in [k for k, v in _PROGRESO_LOCAL.items() if ahora - v["t"] > _SEGUNDOS_PROGRESO_LOCAL]:
            del _PROGRESO_LOCAL[clave]
        actual = _PROGRESO_LOCAL.setdefault(id_progreso, {"fase": None, "pasos": [], "t": ahora})
        actual["t"] = ahora
        if evento.get("tipo") == "fase":
            actual["fase"] = evento.get("fase")
        elif evento.get("tipo") == "paso":
            paso = {"herramienta": str(evento.get("herramienta") or ""), "etiqueta": str(evento.get("etiqueta") or ""),
                    "estado": evento.get("estado") if evento.get("estado") in ("running", "ok", "failed") else "running"}
            indice = evento.get("indice")
            pasos = actual["pasos"]
            if isinstance(indice, int) and 0 <= indice < len(pasos):
                pasos[indice] = paso
            else:
                pasos.append(paso)

from .agente_progreso import progreso, turno, eventos_sse, resultado_de_eventos, _turno_en_vivo, propuestas, situacion, _rutas_en, corregir, decidir  # noqa: E402

