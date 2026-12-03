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

def leer_huellas(ruta):
    huellas = {}
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            partes = linea.rstrip("\n").split("  ", 1)
            if len(partes) == 2 and re.match(r"^[0-9a-f]{64}$", partes[0]):
                huellas[partes[1]] = partes[0]
    return huellas


def archivos_alterados(carpeta):
    """Archivos de ARCHIVOS.sha256 que faltan o cambiaron. None si la versión no trae la lista."""
    lista = os.path.join(carpeta, ARCHIVOS)
    if not os.path.isfile(lista):
        return None
    malos = []
    for rel, huella in sorted(leer_huellas(lista).items()):
        ruta = os.path.join(carpeta, *rel.split("/"))
        if not os.path.isfile(ruta) or sha256(ruta) != huella:
            malos.append(rel)
    return malos


def comprobar_contenido(carpeta, version):
    for rel in ("motor/uxyngraphar.py", "motor/VERSION", "motor/cli.py", "motor/distribucion/arranque.py", ARCHIVOS):
        if not os.path.isfile(os.path.join(carpeta, *rel.split("/"))):
            raise ErrorInstalacion("Al sistema le falta {}; no lo instalo.".format(rel))
    with open(os.path.join(carpeta, "motor", "VERSION"), encoding="utf-8") as f:
        dice = f.read().strip()
    if dice != version:
        raise ErrorInstalacion("El sistema dice ser la versión {} y se esperaba {}; no lo instalo.".format(dice or "?", version))
    malos = archivos_alterados(carpeta)
    if malos:
        raise ErrorInstalacion("El sistema no coincide con su lista de huellas ({}); no lo instalo.".format(", ".join(malos[:5])))


def leer_marca(carpeta):
    """La marca de una versión completa de esta línea, o None (incompleta, dañada o del legado)."""
    try:
        with open(os.path.join(carpeta, ".completa"), encoding="utf-8") as f:
            marca = json.loads(f.read())
    except (OSError, ValueError):
        return None
    if not isinstance(marca, dict) or marca.get("linea") != LINEA or marca.get("version") != os.path.basename(carpeta):
        return None
    if not os.path.isfile(os.path.join(carpeta, "motor", "uxyngraphar.py")):
        return None
    return marca


def version_completa(carpeta):
    return leer_marca(carpeta) is not None


def huella_zip_publicada(version, intentos=2, espera=15):
    """SHA256 del zip de esa versión en la release, o None si la lista remota no lo trae."""
    nombre_zip = "uxyngraphar-{}.zip".format(version)
    trabajo = tempfile.mkdtemp(prefix=".sumas-")
    try:
        ruta = os.path.join(trabajo, "SHA256SUMS")
        descargar(url_de(version, "SHA256SUMS"), ruta, intentos=intentos, espera=espera)
        return leer_sumas(ruta).get(nombre_zip)
    finally:
        shutil.rmtree(trabajo, ignore_errors=True)


def coincide_con_publicada(carpeta, version):
    """True si la marca local apunta al mismo zip que la release. Sin red, confía en lo local (con aviso)."""
    marca = leer_marca(carpeta)
    if not marca or not marca.get("sha256"):
        return False
    try:
        remota = huella_zip_publicada(version)
    except ErrorInstalacion:
        decir("  Aviso: no pude comprobar la release remota; uso la copia local de {}.".format(version), "aviso")
        return True
    if not remota:
        return False
    return remota == marca["sha256"]


def es_legado(carpeta):
    """Carpeta de una versión del legado (instalada por los instaladores 1.0.0-1.2.4 antiguos)."""
    if os.path.isfile(os.path.join(carpeta, "motor", "uxyngraphar.py")):
        return False
    return os.path.isfile(os.path.join(carpeta, ".completa")) or os.path.isfile(os.path.join(carpeta, "uxyngraphar.py"))


def clave_version(v):
    return tuple(int(x) for x in v.split("."))


def versiones_guardadas(home):
    raiz = os.path.join(home, "versiones")
    if not os.path.isdir(raiz):
        return []
    lista = [v for v in os.listdir(raiz) if VERSION_RE.match(v) and version_completa(os.path.join(raiz, v))]
    return sorted(lista, key=clave_version)


def version_activa(home):
    try:
        with open(os.path.join(home, "actual"), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def escribir_atomico(ruta, texto):
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)
    os.replace(tmp, ruta)


def apartar_legado(home):
    """Mueve las versiones del legado de versiones/ a legado/: así nunca se activan ni chocan con números nuevos.
    Devuelve [(origen, destino)] para poder deshacerlo si la instalación falla."""
    raiz = os.path.join(home, "versiones")
    movidas = []
    for nombre in sorted(os.listdir(raiz)) if os.path.isdir(raiz) else []:
        origen = os.path.join(raiz, nombre)
        if not (VERSION_RE.match(nombre) and os.path.isdir(origen) and es_legado(origen)):
            continue
        destino = os.path.join(home, "legado", nombre)
        n = 1
        while os.path.exists(destino):
            n += 1
            destino = os.path.join(home, "legado", "{}-{}".format(nombre, n))
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        try:
            shutil.move(origen, destino)
        except OSError:
            continue
        movidas.append((origen, destino))
    if movidas:
        decir("  Versiones del legado apartadas en {}: {}.".format(os.path.join(home, "legado"),
                                                                ", ".join(os.path.basename(o) for o, _ in movidas)), "paso")
    return movidas


def devolver_legado(movidas):
    for origen, destino in reversed(movidas):
        if os.path.isdir(destino) and not os.path.exists(origen):
            try:
                shutil.move(destino, origen)
            except OSError:
                pass


def limpiar_restos(home):
    raiz = os.path.join(home, "versiones")
    for nombre in os.listdir(raiz) if os.path.isdir(raiz) else []:
        ruta = os.path.join(raiz, nombre)
        if nombre.endswith((".tmp", ".viejo")) or (VERSION_RE.match(nombre) and not version_completa(ruta) and not es_legado(ruta)):
            shutil.rmtree(ruta, ignore_errors=True)
    for nombre in os.listdir(home):
        if nombre.startswith(".descarga-"):
            shutil.rmtree(os.path.join(home, nombre), ignore_errors=True)


def entorno_motor(home):
    return dict(os.environ, UXYNGRAPHAR_HOME=home, UXYNGRAPHAR_BIN=os.environ.get("UXYNGRAPHAR_BIN") or carpeta_bin(home),
                PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")


def ejecutar_motor(carpeta, home, *args):
    """Ejecuta motor/uxyngraphar.py de una versión concreta. Devuelve (código, salida)."""
    cli = os.path.join(carpeta, "motor", "uxyngraphar.py")
    try:
        r = subprocess.run([sys.executable, cli] + list(args), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           stdin=subprocess.DEVNULL, env=entorno_motor(home), timeout=300)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, str(exc)
    return r.returncode, r.stdout.decode("utf-8", "replace")


def prueba_de_humo(carpeta, home, version):
    """La versión arranca, importa todos sus módulos y su catálogo valida, sin tocar nada de la casa."""
    codigo, salida = ejecutar_motor(carpeta, home, "_autocomprobar")
    if codigo != 0 or ("ok " + version) not in salida:
        raise ErrorInstalacion("La versión {} no pasa su comprobación de arranque; no la activo:\n{}".format(version, salida.strip()[-2000:]))


def instalar_version(home, version, forzar=False):
    """Descarga, verifica, prueba y deja lista versiones/X.Y.Z. False si ya estaba completa (y no se fuerza).

    Si hay una carpeta local con el mismo número pero otra huella que la release (p. ej. tras reiniciar tags),
    la descarta y vuelve a bajar: el número de versión solo no basta.
    """
    final = os.path.join(home, "versiones", version)
    _, fallos = rescatar_catalogo(home)   # lo que la persona escribió dentro de versiones/ sale antes de tocar nada
    if fallos and os.path.exists(final) and any(v == version for v, _, _ in sistemas_de_autor_en_versiones(home)):
        raise ErrorInstalacion("No pude poner a salvo los sistemas que escribiste dentro de {}: {}. No toco esa versión; "
                               "muévelos a {} y vuelve a intentarlo.".format(final, "; ".join(fallos), carpeta_catalogo_autor(home)))
    if version_completa(final) and not forzar:
        if coincide_con_publicada(final, version):
            return False
        decir("  La copia local de {} no coincide con la release publicada; la descargo de nuevo.".format(version), "aviso")
    os.makedirs(os.path.dirname(final), exist_ok=True)
    trabajo = tempfile.mkdtemp(prefix=".descarga-", dir=home)
    tmp = final + ".tmp"
    try:
        nombre_zip = "uxyngraphar-{}.zip".format(version)
        decir("  Descargando la versión {}...".format(version), "paso")
        ruta_sumas = os.path.join(trabajo, "SHA256SUMS")
        descargar(url_de(version, "SHA256SUMS"), ruta_sumas)
        sumas = leer_sumas(ruta_sumas)
        if nombre_zip not in sumas:
            raise ErrorInstalacion("La lista de huellas (SHA256SUMS) no incluye {}; no instalo nada.".format(nombre_zip))
        ruta_zip = os.path.join(trabajo, nombre_zip)
        descargar(url_de(version, nombre_zip), ruta_zip)
        if sha256(ruta_zip) != sumas[nombre_zip]:
            raise ErrorInstalacion("La descarga no coincide con su huella SHA256; no instalo nada. Vuelve a intentarlo y, si se repite, avísalo en el repositorio.")
        decir("  Huella SHA256 verificada.", "ok")
        verificar_procedencia(ruta_zip, version)
        try:
            extraer_seguro(ruta_zip, tmp, "uxyngraphar-{}/".format(version))
        except zipfile.BadZipFile:
            raise ErrorInstalacion("El sistema descargado está dañado; no instalo nada.") from None
        comprobar_contenido(tmp, version)
        prueba_de_humo(tmp, home, version)
        decir("  Comprobación de arranque superada.", "ok")
        marca = {"linea": LINEA, "formato": FORMATO_MARCA, "version": version, "sha256": sumas[nombre_zip],
                 "instalada": time.strftime("%Y-%m-%dT%H:%M:%S")}
        escribir_atomico(os.path.join(tmp, ".completa"), json.dumps(marca, indent=2) + "\n")
        viejo = final + ".viejo"
        if os.path.exists(final):
            shutil.rmtree(viejo, ignore_errors=True)
            os.replace(final, viejo)
        try:
            os.replace(tmp, final)
        except OSError:
            if os.path.exists(viejo) and not os.path.exists(final):
                os.replace(viejo, final)
            raise
        shutil.rmtree(viejo, ignore_errors=True)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    finally:
        shutil.rmtree(trabajo, ignore_errors=True)
    return True

