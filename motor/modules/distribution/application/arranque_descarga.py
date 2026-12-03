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
def carpeta_home():
    propia = os.environ.get("UXYNGRAPHAR_HOME")
    if propia:
        return os.path.abspath(os.path.expanduser(propia))
    if ES_WINDOWS:
        base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
        return os.path.join(base, "uxyngraphar")
    return os.path.join(os.path.expanduser("~"), ".uxyngraphar")
def home_propio():
    """True si UXYNGRAPHAR_HOME cambia la carpeta base y no hay UXYNGRAPHAR_BIN que diga dónde va el comando."""
    return bool(os.environ.get("UXYNGRAPHAR_HOME")) and not os.environ.get("UXYNGRAPHAR_BIN")
def carpeta_bin(home):
    # Con una carpeta base propia (pruebas, instalaciones aparte) el comando va dentro de ella:
    # así nunca pisa el ~/.local/bin de la instalación normal ni deja un comando que apunte a una carpeta temporal.
    if ES_WINDOWS or home_propio():
        return os.path.join(home, "bin")
    return os.path.abspath(os.path.expanduser(os.environ.get("UXYNGRAPHAR_BIN") or os.path.join("~", ".local", "bin")))
def url_base():
    return os.environ.get("UXYNGRAPHAR_URL_BASE", "https://github.com/" + REPO + "/releases").rstrip("/")
def url_de(version, archivo):
    return "{}/download/v{}/{}".format(url_base(), version, archivo)
def url_ultima(archivo):
    return url_base() + "/latest/download/" + archivo
def _es_error_certificado(exc):
    return "CERTIFICATE_VERIFY_FAILED" in str(exc)
def _descargar_con_curl(url, destino, espera):
    curl = shutil.which("curl")
    if not curl:
        return False
    r = subprocess.run([curl, "-fsSL", "--max-time", str(espera), "-o", destino, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # noqa: PLW1510 - el código de salida se lee aparte
    return r.returncode == 0
def descargar(url, destino, intentos=3, espera=60):
    ultimo = None  # type: Exception | None
    for n in range(intentos):
        try:
            peticion = urllib.request.Request(url, headers={"User-Agent": "uxyngraphar-instalador"})  # noqa: S310 - URL https fija del propio kit o de 127.0.0.1
            with urllib.request.urlopen(peticion, timeout=espera) as r, open(destino, "wb") as f:  # noqa: S310 - URL https fija del propio kit o de 127.0.0.1
                shutil.copyfileobj(r, f)
            return
        except urllib.error.HTTPError as exc:
            exc.close()
            if exc.code == 404:
                raise ErrorInstalacion("No existe {} (404). Comprueba que esa versión esté publicada y que el repositorio sea público.".format(url)) from None
            ultimo = exc
        except (urllib.error.URLError, OSError) as exc:
            if _es_error_certificado(exc):
                if _descargar_con_curl(url, destino, espera):
                    return
                raise ErrorInstalacion("Python no puede verificar los certificados HTTPS. En macOS ejecuta «Install Certificates.command» "
                                       "(carpeta Aplicaciones > Python 3.x) y repite el comando.") from None
            ultimo = exc
        if n + 1 < intentos:
            time.sleep(n + 1)
    raise ErrorInstalacion("No pude descargar {} ({}). Revisa tu conexión o el proxy (variable HTTPS_PROXY) y vuelve a intentarlo.".format(url, ultimo))
def _gh_no_disponible(salida):
    """gh está, pero no puede consultar a GitHub (sin sesión, sin red): no es una prueba de que la descarga sea mala."""
    texto = salida.lower()
    return any(s in texto for s in ("gh auth login", "authentication", "http 401", "http 403", "could not resolve",
                                    "connection", "timeout", "network", "rate limit", "no such host", "dial tcp"))
def verificar_procedencia(ruta, version):
    """Comprueba con `gh attestation verify` que el archivo lo construyó el workflow del repositorio del kit. True si
    queda verificada; False (con aviso) si no se puede comprobar; ErrorInstalacion si gh dice que no corresponde."""
    if os.environ.get("UXYNGRAPHAR_URL_BASE"):
        decir("  Aviso: descarga desde UXYNGRAPHAR_URL_BASE, no desde las releases de GitHub: no compruebo la procedencia.", "aviso")
        return False
    if clave_version(version) < PRIMERA_ATESTADA:
        decir("  La versión {} se publicó antes de las atestaciones de procedencia: solo se comprueba su huella SHA256.".format(version), "aviso")
        return False
    if OPCIONES["sin_firma"] or os.environ.get("UXYNGRAPHAR_SIN_FIRMA") == "1":
        decir("  Aviso: --sin-firma: no compruebo la procedencia, solo la huella SHA256.", "aviso")
        return False
    gh = shutil.which("gh")
    if not gh:
        decir("  Aviso: sin la CLI de GitHub (gh) no puedo comprobar la procedencia de la descarga; solo su huella SHA256. "
              "Para la vía verificable, ver SECURITY.md del kit.", "aviso")
        return False
    try:
        r = subprocess.run([gh, "attestation", "verify", ruta, "--repo", REPO], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, errors="replace", timeout=120)
    except (OSError, subprocess.SubprocessError) as exc:
        decir("  Aviso: no pude ejecutar gh para comprobar la procedencia ({}); solo la huella SHA256.".format(exc), "aviso")
        return False
    if r.returncode == 0:
        decir("  Procedencia verificada: lo construyó el workflow de {}.".format(REPO), "ok")
        return True
    if _gh_no_disponible(r.stdout):
        decir("  Aviso: gh no pudo consultar a GitHub (¿sin sesión o sin red?); solo compruebo la huella SHA256.", "aviso")
        return False
    raise ErrorInstalacion("La atestación de procedencia de {} no corresponde a {}; no instalo nada.\n{}\n"
                           "Si sabes lo que haces, --sin-firma instala sin comprobarla.".format(os.path.basename(ruta), REPO, r.stdout.strip()[-1500:]))
def sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()
def leer_sumas(ruta):
    sumas = {}
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            partes = linea.strip().split()
            if len(partes) == 2 and re.match(r"^[0-9a-f]{64}$", partes[0]):
                sumas[partes[1].lstrip("*")] = partes[0]
    return sumas
def version_de_sumas(sumas):
    for nombre in sumas:
        m = re.match(r"^uxyngraphar-(\d+\.\d+\.\d+)\.zip$", nombre)
        if m:
            return m.group(1)
    return ""
def ruta_segura(nombre, prefijo):
    if not nombre.startswith(prefijo) or "\\" in nombre or nombre.startswith("/") or ":" in nombre:
        return False
    partes = nombre.split("/")
    return ".." not in partes and "" not in partes[:-1]
def extraer_seguro(ruta_zip, destino, prefijo):
    with zipfile.ZipFile(ruta_zip) as z:
        infos = z.infolist()
        if sum(i.file_size for i in infos) > TAMANO_MAXIMO:
            raise ErrorInstalacion("El sistema descomprimido es demasiado grande; no lo instalo.")
        for info in infos:
            enlace = (info.external_attr >> 16) & 0o170000 == 0o120000
            if not ruta_segura(info.filename, prefijo) or enlace:
                raise ErrorInstalacion("El sistema contiene una ruta no permitida ({}); no instalo nada.".format(info.filename))
        for info in infos:
            rel = info.filename[len(prefijo):]
            if not rel or info.filename.endswith("/"):
                continue
            dst = os.path.join(destino, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with z.open(info) as origen, open(dst, "wb") as salida:
                shutil.copyfileobj(origen, salida)

from .arranque_descarga_leer import leer_huellas, archivos_alterados, comprobar_contenido, leer_marca, version_completa, huella_zip_publicada, coincide_con_publicada, es_legado, clave_version, versiones_guardadas, version_activa, escribir_atomico, apartar_legado, devolver_legado, limpiar_restos, entorno_motor, ejecutar_motor, prueba_de_humo, instalar_version  # noqa: E402
from .arranque_descarga_carpeta import carpeta_catalogo_autor, sistemas_de_autor_en_versiones, _version_sistema, _ruta_libre, rescatar_catalogo, podar_versiones, respaldar_casa, restaurar_casa  # noqa: E402

