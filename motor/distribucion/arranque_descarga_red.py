# Descarga y verificación (hermano de arranque_descarga.py).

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


# <solo-repositorio>
from arranque_descarga import (  # noqa: E402
    ErrorInstalacion, OPCIONES, REPO, PRIMERA_ATESTADA, clave_version, decir, carpeta_bin,
    TAMANO_MAXIMO, LINEA, FORMATO_MARCA,
)
from arranque_descarga_versiones import (  # noqa: E402
    carpeta_catalogo_autor, coincide_con_publicada, comprobar_contenido, escribir_atomico,
    prueba_de_humo, rescatar_catalogo, sistemas_de_autor_en_versiones, version_completa,
)
# </solo-repositorio>
