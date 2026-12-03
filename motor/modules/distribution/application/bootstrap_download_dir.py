#!/usr/bin/env python3
# Instalador de una linea de uxyngraphar (solo biblioteca estandar, cualquier sistema).
#   Linux/macOS:  curl -fsSL https://github.com/uxlelmar-eaac/uxyngraphar-kit/releases/latest/download/instalar-uxyngraphar.py | python3 -
#   Windows:      irm https://github.com/uxlelmar-eaac/uxyngraphar-kit/releases/latest/download/instalar-uxyngraphar.py | py -
#   Opciones (detras de "python3 -"):  --version X.Y.Z   --sin-path   --consola   --accesos menu,escritorio,barra   --sin-accesos
#                                      --sin-firma (no comprobar la procedencia con gh)   --help
# El archivo publicado es este (descarga y verificacion) + accesos.py (accesos directos) + arranque.py (lanzador, PATH y main), unidos por
# motor/distribucion/publicar.py. Reglas de ambos (las comprueban las pruebas de motor/pruebas/test_instalador.py):
#   - Todo el codigo vive en funciones y solo se ejecuta en la ultima linea: si la descarga se corta, no hace nada.
#   - El archivo publicado solo lleva ASCII (publicar.py escribe los acentos como \uXXXX): PowerShell 5.1
#     estropea los acentos al pasar texto por tuberia. Aqui no se usan cadenas r"..." con acentos.
#   - Sintaxis valida en Python 3.6, para poder avisar con claridad si el Python es demasiado viejo.

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

REPO = "uxlelmar-eaac/uxyngraphar-kit"
VERSION = "__VERSION__"   # publicar.py la fija al publicar; en el repositorio queda sin fijar
PYTHON_MINIMO = (3, 10)
MARCA = "uxyngraphar-lanzador"
BLOQUE_INI = "# >>> uxyngraphar >>>"
BLOQUE_FIN = "# <<< uxyngraphar <<<"
VERSIONES_GUARDADAS = 3
TAMANO_MAXIMO = 200 * 1024 * 1024
ES_WINDOWS = os.name == "nt"
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
LINEA = "uxyngraphar"        # marca de las versiones de esta línea; las del legado (1.0.0-1.2.4 antiguas) no la llevan
FORMATO_MARCA = 1
ARCHIVOS = "ARCHIVOS.sha256"  # huellas de cada archivo de la versión (dentro del zip)
CASA_DATOS = ("proyectos.json", "instalacion.json", "casa.json", "flujos")   # lo que se respalda antes de cambiar de versión
CATALOGO_AUTOR = "catalogo"   # sistemas que escribe la persona (crear, generar, Taller): en la casa, nunca dentro de versiones/
RESPALDOS_CASA = 5
PRIMERA_ATESTADA = (1, 3, 0)  # desde esta versión, cada release lleva atestación de procedencia (actions/attest-build-provenance)
OPCIONES = {"sin_firma": False}   # --sin-firma: no comprobar la procedencia (solo la huella SHA256)

def carpeta_catalogo_autor(home, por_defecto=None):
    """Carpeta del catálogo de quien escribe sistemas: UXYNGRAPHAR_CATALOGO, «catalogo_local» de casa.json o, si no,
    `por_defecto` (<home>/catalogo/). Vive fuera de versiones/: reparar, actualizar, cambiar de versión o podar no la tocan."""
    elegida = os.environ.get("UXYNGRAPHAR_CATALOGO", "")
    if not elegida:
        try:
            with open(os.path.join(home, "casa.json"), encoding="utf-8") as f:
                datos = json.load(f)
        except (OSError, ValueError):
            datos = {}
        valor = datos.get("catalogo_local") if isinstance(datos, dict) else None
        elegida = valor if isinstance(valor, str) else ""
    if elegida:
        return os.path.abspath(os.path.expanduser(elegida))
    return por_defecto or os.path.join(home, CATALOGO_AUTOR)


def sistemas_de_autor_en_versiones(home):
    """[(versión, id, ruta)] de los sistemas escritos por la persona dentro de versiones/*/sistemas-de-gobernanza/ (donde
    los guardaban «crear» y el Taller hasta la 1.5.15). No cuenta lo que trae la propia versión: _base y lo que figure en
    su ARCHIVOS.sha256."""
    raiz = os.path.join(home, "versiones")
    salida = []  # type: list
    for version in sorted(os.listdir(raiz)) if os.path.isdir(raiz) else []:
        cat = os.path.join(raiz, version, "sistemas-de-gobernanza")
        if not os.path.isdir(cat):
            continue
        lista = os.path.join(raiz, version, ARCHIVOS)
        try:
            propios = leer_huellas(lista) if os.path.isfile(lista) else {}
        except (OSError, ValueError):
            propios = {}
        for pid in sorted(os.listdir(cat)):
            ruta = os.path.join(cat, pid)
            manifiesto = (os.path.join(ruta, "sistema.uxyn.json") if os.path.isfile(os.path.join(ruta, "sistema.uxyn.json"))
                          else os.path.join(ruta, "sistema.json") if os.path.isfile(os.path.join(ruta, "sistema.json")) else "")
            if pid.startswith(("_", ".", "!")) or not manifiesto:
                continue
            if "sistemas-de-gobernanza/{}/sistema.uxyn.json".format(pid) in propios:
                continue
            salida.append((version, pid, ruta))
    return salida


def _version_sistema(ruta):
    for nombre in ("sistema.uxyn.json", "sistema.json"):
        try:
            with open(os.path.join(ruta, nombre), encoding="utf-8") as f:
                return tuple(int(x) for x in str(json.load(f).get("version", "")).split("."))
        except (OSError, ValueError, AttributeError):
            continue
    return ()


def _ruta_libre(ruta):
    destino, n = ruta, 1
    while os.path.exists(destino):
        n += 1
        destino = "{}-{}".format(ruta, n)
    return destino


def rescatar_catalogo(home):
    """Pone a salvo, en el catálogo del autor (carpeta_catalogo_autor), los sistemas escritos dentro de versiones/ antes
    de que reparar, actualizar o podar borren esa carpeta. Si el id ya está en el catálogo, se queda la versión más alta
    y la otra va a respaldos/catalogo/: nunca se pierde ninguna. Devuelve (hechos, fallos): textos para la persona."""
    hechos = []  # type: list
    fallos = []  # type: list
    encontrados = sistemas_de_autor_en_versiones(home)
    if not encontrados:
        return hechos, fallos
    destino_raiz = carpeta_catalogo_autor(home)
    apartados = os.path.join(home, "respaldos", "catalogo")
    for version, pid, ruta in encontrados:
        destino = os.path.join(destino_raiz, pid)
        try:
            os.makedirs(destino_raiz, exist_ok=True)
            if not os.path.exists(destino):
                shutil.move(ruta, destino)
                hechos.append("{}: rescatado de versiones/{} a {}".format(pid, version, destino))
                continue
            os.makedirs(apartados, exist_ok=True)
            if _version_sistema(ruta) > _version_sistema(destino):
                otro = _ruta_libre(os.path.join(apartados, pid))
                shutil.move(destino, otro)
                shutil.move(ruta, destino)
                hechos.append("{}: la copia de versiones/{} era más nueva; queda en {} (la anterior, en {})".format(pid, version, destino, otro))
            else:
                otro = _ruta_libre(os.path.join(apartados, "{}-{}".format(pid, version)))
                shutil.move(ruta, otro)
                hechos.append("{}: ya estaba en {}; la copia de versiones/{} queda en {}".format(pid, destino, version, otro))
        except OSError as exc:
            fallos.append("{}: no pude ponerlo a salvo desde versiones/{} ({})".format(pid, version, exc))
    for h in hechos:
        decir("  Tu sistema " + h + ".", "paso")
    return hechos, fallos


def podar_versiones(home, protegidas):
    """Deja como mucho VERSIONES_GUARDADAS versiones; nunca borra las protegidas (activa, anterior, última buena) ni
    una versión que aún guarde sistemas escritos por la persona (si no se pudieron poner a salvo)."""
    rescatar_catalogo(home)
    protegidas = set(v for v in protegidas if v)
    protegidas |= set(v for v, _, _ in sistemas_de_autor_en_versiones(home))
    candidatas = [v for v in versiones_guardadas(home) if v not in protegidas]
    sobran = max(0, len(candidatas) + len(protegidas) - VERSIONES_GUARDADAS)
    for v in candidatas[:sobran]:
        shutil.rmtree(os.path.join(home, "versiones", v), ignore_errors=True)


def respaldar_casa(home):
    """Copia los datos de la casa (proyectos, registro, flujos guardados) a respaldos/casa-<fecha>/. Devuelve la carpeta."""
    destino = os.path.join(home, "respaldos", "casa-" + time.strftime("%Y%m%d-%H%M%S"))
    n = 1
    while os.path.exists(destino):
        n += 1
        destino = destino.rsplit("~", 1)[0] + "~{}".format(n)
    os.makedirs(destino)
    for nombre in CASA_DATOS:
        origen = os.path.join(home, nombre)
        if os.path.isdir(origen):
            shutil.copytree(origen, os.path.join(destino, nombre))
        elif os.path.isfile(origen):
            shutil.copy2(origen, os.path.join(destino, nombre))
    escribir_atomico(os.path.join(destino, ".completo"), "\n")
    raiz = os.path.dirname(destino)
    viejos = sorted(d for d in os.listdir(raiz) if d.startswith("casa-"))
    for d in viejos[:max(0, len(viejos) - RESPALDOS_CASA)]:
        shutil.rmtree(os.path.join(raiz, d), ignore_errors=True)
    return destino


def restaurar_casa(home, respaldo):
    """Devuelve la casa al estado del respaldo (solo los datos de CASA_DATOS)."""
    if not respaldo or not os.path.isfile(os.path.join(respaldo, ".completo")):
        return False
    for nombre in CASA_DATOS:
        actual = os.path.join(home, nombre)
        guardado = os.path.join(respaldo, nombre)
        if os.path.isdir(actual):
            shutil.rmtree(actual, ignore_errors=True)
        elif os.path.isfile(actual):
            os.remove(actual)
        if os.path.isdir(guardado):
            shutil.copytree(guardado, actual)
        elif os.path.isfile(guardado):
            shutil.copy2(guardado, actual)
    return True

from .bootstrap_download import decir  # noqa: E402
from .bootstrap_download_read import escribir_atomico, leer_huellas, versiones_guardadas  # noqa: E402

