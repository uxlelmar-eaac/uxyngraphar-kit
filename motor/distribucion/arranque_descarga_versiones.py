# Versiones y rescate del catálogo (hermano de arranque_descarga.py).

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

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

# <solo-repositorio>
from arranque_descarga import (  # noqa: E402
    decir, VERSION_RE, LINEA, ARCHIVOS, CASA_DATOS, CATALOGO_AUTOR, VERSIONES_GUARDADAS, RESPALDOS_CASA,
    ErrorInstalacion, clave_version, carpeta_bin,
)
from arranque_descarga_red import descargar, leer_sumas, sha256, url_de  # noqa: E402
# </solo-repositorio>
