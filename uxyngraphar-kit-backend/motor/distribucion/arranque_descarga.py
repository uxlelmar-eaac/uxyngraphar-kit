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


class ErrorInstalacion(Exception):
    pass


PASOS = []  # type: list  # todo lo que se dice en la consola, en texto plano; el panel de bienvenida lo muestra al terminar

# Marcas y colores de la consola (este archivo se publica solo y no puede importar nada del kit).
MARCAS = {"ok": "\u2713", "aviso": "!", "error": "\u2715", "paso": "\u2022"}
MARCAS_ASCII = {"ok": "+", "aviso": "!", "error": "x", "paso": "-"}
COLORES = {"ok": "32", "aviso": "33", "error": "31", "paso": "2", "titulo": "1", "seccion": "1"}


def color_activo(flujo):
    if os.environ.get("NO_COLOR") or os.environ.get("TERM") == "dumb":
        return False
    try:
        if not flujo.isatty():
            return False
    except (AttributeError, ValueError):
        return False
    if ES_WINDOWS:
        try:
            os.system("")   # activa los colores de la consola en Windows 10+  # noqa: S605 - os.system("") sin argumentos: solo activa los colores de la consola de Windows
        except Exception:  # noqa: BLE001
            return False
    return True


def _pintar(texto, tipo, flujo):
    return "\x1b[{}m{}\x1b[0m".format(COLORES[tipo], texto) if texto and color_activo(flujo) else texto


def _marca(tipo, flujo):
    simbolo = MARCAS[tipo]
    try:
        simbolo.encode(getattr(flujo, "encoding", None) or "utf-8")
    except (UnicodeEncodeError, LookupError):
        simbolo = MARCAS_ASCII[tipo]
    return _pintar(simbolo, tipo, flujo)


def formatear(texto, tipo, flujo):
    """Respeta los saltos y la sangría del texto; pone la marca delante y colorea la primera línea."""
    if not tipo:
        return texto
    cuerpo = texto.lstrip("\n ")
    prefijo = texto[:len(texto) - len(cuerpo)]
    primera, _, resto = cuerpo.partition("\n")
    if tipo in MARCAS:
        color = _pintar(primera, tipo, flujo) if tipo in ("error", "aviso") else primera
        primera = _marca(tipo, flujo) + " " + color
    else:
        primera = _pintar(primera, tipo, flujo)
    return prefijo + primera + ("\n" + resto if resto else "")


def decir(texto="", tipo=""):
    """Escribe en la consola. tipo: ok, aviso, paso (con marca) o titulo, seccion (resaltado)."""
    PASOS.append(texto)
    print(formatear(texto, tipo, sys.stdout), flush=True)


def fallo(texto):
    PASOS.append("ERROR: " + texto)
    print("\n" + formatear("ERROR: " + texto, "error", sys.stderr), file=sys.stderr, flush=True)


def preparar_consola():
    for flujo in (sys.stdout, sys.stderr):
        reconfigurar = getattr(flujo, "reconfigure", None)
        try:
            if reconfigurar is not None:
                reconfigurar(errors="replace")
        except (AttributeError, ValueError):
            pass


def problema_python(info=None):
    """Texto del problema si este Python no sirve; cadena vacía si sirve."""
    v = tuple((info or sys.version_info)[:2])
    if v >= PYTHON_MINIMO:
        return ""
    if sys.platform == "darwin":
        como = "Instala Python 3.10 o superior desde https://www.python.org/downloads/ (o con: brew install python) y repite el comando."
    elif ES_WINDOWS:
        como = "Instala Python desde https://www.python.org/downloads/ (marca «Add python.exe to PATH») y repite el comando."
    else:
        como = "Instala python3.10 o superior con el gestor de paquetes de tu sistema y repite el comando."
    return "uxyngraphar necesita Python 3.10 o superior y este es {}.{}. {}".format(v[0], v[1], como)


# Casa del kit en el equipo (datos, versiones, catálogo). Distinta de la carpeta
# `.uxyngraphar/` dentro de cada proyecto.
CASA_LOCAL = "uxyngraphar-local"
CASA_LOCAL_DOT = "." + CASA_LOCAL
CASA_LEGADA = "uxyngraphar"
CASA_LEGADA_DOT = "." + CASA_LEGADA


def _casa_por_defecto():
    if ES_WINDOWS:
        base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
        return os.path.join(base, CASA_LOCAL)
    return os.path.join(os.path.expanduser("~"), CASA_LOCAL_DOT)


def _casa_legada():
    if ES_WINDOWS:
        base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
        return os.path.join(base, CASA_LEGADA)
    return os.path.join(os.path.expanduser("~"), CASA_LEGADA_DOT)


def parece_casa_kit(path):
    """True si la carpeta parece la casa del kit (no un `.uxyngraphar/` de proyecto)."""
    if not path or not os.path.isdir(path):
        return False
    for nombre in ("versiones", "actual", "casa.json", "instalacion.json"):
        if os.path.exists(os.path.join(path, nombre)):
            return True
    return False


def _misma_ruta(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def _migrar_casa_legada(legado, nuevo):
    """Renombra ~/.uxyngraphar -> ~/.uxyngraphar-local si hace falta. Devuelve la ruta a usar."""
    if os.path.isdir(nuevo):
        return nuevo
    if not parece_casa_kit(legado):
        return nuevo
    try:
        os.rename(legado, nuevo)
        return nuevo
    except OSError:
        return legado


def carpeta_home():
    """Carpeta de datos del kit: `~/.uxyngraphar-local` (o `UXYNGRAPHAR_HOME`).

    Migra en caliente desde `~/.uxyngraphar` cuando esa carpeta es la casa del kit
    (versiones/, casa.json, …), para no confundirla con `.uxyngraphar/` de un proyecto.
    """
    propio = os.environ.get("UXYNGRAPHAR_HOME")
    nuevo = _casa_por_defecto()
    legado = _casa_legada()
    if propio:
        path = os.path.abspath(os.path.expanduser(propio))
        if _misma_ruta(path, legado):
            path = _migrar_casa_legada(legado, nuevo)
            if _misma_ruta(path, nuevo):
                os.environ["UXYNGRAPHAR_HOME"] = path
        return path
    return _migrar_casa_legada(legado, nuevo)


def home_propio():
    """True si UXYNGRAPHAR_HOME cambia la carpeta base y no hay UXYNGRAPHAR_BIN que diga dónde va el comando."""
    return bool(os.environ.get("UXYNGRAPHAR_HOME")) and not os.environ.get("UXYNGRAPHAR_BIN")


def carpeta_bin(home):
    # Con una carpeta base propia (pruebas, instalaciones aparte) el comando va dentro de ella:
    # así nunca pisa el ~/.local/bin de la instalación normal ni deja un comando que apunte a una carpeta temporal.
    if ES_WINDOWS or home_propio():
        return os.path.join(home, "bin")
    return os.path.abspath(os.path.expanduser(os.environ.get("UXYNGRAPHAR_BIN") or os.path.join("~", ".local", "bin")))


def clave_version(v):
    return tuple(int(x) for x in v.split("."))


# <solo-repositorio>  (publicar.py quita este bloque: en el archivo publicado va concatenado con sus hermanos)
from arranque_descarga_versiones import leer_huellas, archivos_alterados, comprobar_contenido, leer_marca, version_completa, huella_zip_publicada, coincide_con_publicada, es_legado, versiones_guardadas, version_activa, escribir_atomico, apartar_legado, devolver_legado, limpiar_restos, entorno_motor, ejecutar_motor, prueba_de_humo, carpeta_catalogo_autor, sistemas_de_autor_en_versiones, rescatar_catalogo, podar_versiones, respaldar_casa, restaurar_casa  # noqa: E402,F401
from arranque_descarga_red import (  # noqa: E402,F401
    descargar, verificar_procedencia, sha256, leer_sumas, version_de_sumas, ruta_segura, extraer_seguro,
    instalar_version, url_base, url_de, url_ultima,
)
# </solo-repositorio>
