"""Bootstrap download, provenance attestation, SHA-256 checksum, and safe zip extraction helpers.

Kept Python 3.6 compatible and stdlib-only.
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile

REPO = "uxlelmar-eaac/uxyngraphar-kit"
VERSION = "__VERSION__"
MIN_PYTHON = (3, 10)
LAUNCHER_MARKER = "uxyngraphar-lanzador"
PROFILE_START = "# >>> uxyngraphar >>>"
PROFILE_END = "# <<< uxyngraphar <<<"
KEPT_VERSIONS = 3
MAX_UNZIP_BYTES = 200 * 1024 * 1024
IS_WINDOWS = os.name == "nt"
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
LINE_NAME = "uxyngraphar"
MARKER_FORMAT = 1
FILES_HASH_NAME = "ARCHIVOS.sha256"
HOME_DATA_ITEMS = ("proyectos.json", "instalacion.json", "casa.json", "flujos")
AUTHOR_CATALOG_NAME = "catalogo"
HOME_BACKUPS_LIMIT = 5
FIRST_ATTESTED = (1, 3, 0)
OPTIONS = {"sin_firma": False}


class InstallError(Exception):
    pass


LOG_STEPS = []  # type: list
BADGES = {"ok": "\u2713", "aviso": "!", "error": "\u2715", "paso": "\u2022"}
BADGES_ASCII = {"ok": "+", "aviso": "!", "error": "x", "paso": "-"}
COLORS = {"ok": "32", "aviso": "33", "error": "31", "paso": "2", "titulo": "1", "seccion": "1"}


def is_color_enabled(stream):
    if os.environ.get("NO_COLOR") or os.environ.get("TERM") == "dumb":
        return False
    try:
        if not stream.isatty():
            return False
    except (AttributeError, ValueError):
        return False
    if IS_WINDOWS:
        try:
            os.system("")  # noqa: S605 - enables VT100 ANSI colors on Windows 10+
        except Exception:  # noqa: BLE001
            return False
    return True


def _colorize(text, kind, stream):
    return "\x1b[{}m{}\x1b[0m".format(COLORS[kind], text) if text and is_color_enabled(stream) else text


def _badge(kind, stream):
    symbol = BADGES[kind]
    try:
        symbol.encode(getattr(stream, "encoding", None) or "utf-8")
    except (UnicodeEncodeError, LookupError):
        symbol = BADGES_ASCII[kind]
    return _colorize(symbol, kind, stream)


def format_message(text, kind, stream):
    """Preserve leading newlines/indentation, prepend status badge, and colorize the first line."""
    if not kind:
        return text
    body = text.lstrip("\n ")
    prefix = text[:len(text) - len(body)]
    first, _, rest = body.partition("\n")
    if kind in BADGES:
        styled = _colorize(first, kind, stream) if kind in ("error", "aviso") else first
        first = _badge(kind, stream) + " " + styled
    else:
        first = _colorize(first, kind, stream)
    return prefix + first + ("\n" + rest if rest else "")


def say(text="", kind=""):
    """Print a status line to stdout and append plain text to `LOG_STEPS`."""
    LOG_STEPS.append(text)
    print(format_message(text, kind, sys.stdout), flush=True)


def fail(text):
    LOG_STEPS.append("ERROR: " + text)
    print("\n" + format_message("ERROR: " + text, "error", sys.stderr), file=sys.stderr, flush=True)


def prepare_console():
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        try:
            if reconfigure is not None:
                reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass


def python_issue(info=None):
    """Return an error string if the Python version is below `MIN_PYTHON`, else empty string."""
    ver = tuple((info or sys.version_info)[:2])
    if ver >= MIN_PYTHON:
        return ""
    if sys.platform == "darwin":
        hint = "Instala Python 3.10 o superior desde https://www.python.org/downloads/ (o con: brew install python) y repite el comando."
    elif IS_WINDOWS:
        hint = "Instala Python desde https://www.python.org/downloads/ (marca «Add python.exe to PATH») y repite el comando."
    else:
        hint = "Instala python3.10 o superior con el gestor de paquetes de tu sistema y repite el comando."
    return "uxyngraphar necesita Python 3.10 o superior y este es {}.{}. {}".format(ver[0], ver[1], hint)


# Machine kit home (versions, catalog, receipts). Distinct from per-project `.uxyngraphar/`.
LOCAL_HOME = "uxyngraphar-local"
LOCAL_HOME_DOT = "." + LOCAL_HOME
LEGACY_HOME = "uxyngraphar"
LEGACY_HOME_DOT = "." + LEGACY_HOME


def _default_home():
    if IS_WINDOWS:
        base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
        return os.path.join(base, LOCAL_HOME)
    return os.path.join(os.path.expanduser("~"), LOCAL_HOME_DOT)


def _legacy_home():
    if IS_WINDOWS:
        base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
        return os.path.join(base, LEGACY_HOME)
    return os.path.join(os.path.expanduser("~"), LEGACY_HOME_DOT)


def looks_like_kit_home(path):
    """Return True if the folder looks like the machine kit home (not a project `.uxyngraphar/`)."""
    if not path or not os.path.isdir(path):
        return False
    for name in ("versiones", "actual", "casa.json", "instalacion.json"):
        if os.path.exists(os.path.join(path, name)):
            return True
    return False


def _same_path(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def _migrate_legacy_home(legacy, new):
    if os.path.isdir(new):
        return new
    if not looks_like_kit_home(legacy):
        return new
    try:
        os.rename(legacy, new)
        return new
    except OSError:
        return legacy


def home_dir():
    """Kit data dir: `~/.uxyngraphar-local` (or `UXYNGRAPHAR_HOME`).

    Hot-migrates from `~/.uxyngraphar` when that folder is the kit home, so it is not
    mistaken for a project's `.uxyngraphar/`.
    """
    custom = os.environ.get("UXYNGRAPHAR_HOME")
    new = _default_home()
    legacy = _legacy_home()
    if custom:
        path = os.path.abspath(os.path.expanduser(custom))
        if _same_path(path, legacy):
            path = _migrate_legacy_home(legacy, new)
            if _same_path(path, new):
                os.environ["UXYNGRAPHAR_HOME"] = path
        return path
    return _migrate_legacy_home(legacy, new)


def has_custom_home():
    """Return True if `UXYNGRAPHAR_HOME` overrides home without `UXYNGRAPHAR_BIN`."""
    return bool(os.environ.get("UXYNGRAPHAR_HOME")) and not os.environ.get("UXYNGRAPHAR_BIN")


def bin_dir(home):
    if IS_WINDOWS or has_custom_home():
        return os.path.join(home, "bin")
    return os.path.abspath(os.path.expanduser(os.environ.get("UXYNGRAPHAR_BIN") or os.path.join("~", ".local", "bin")))


def base_url():
    return os.environ.get("UXYNGRAPHAR_URL_BASE", "https://github.com/" + REPO + "/releases").rstrip("/")


def release_url(version, filename):
    return "{}/download/v{}/{}".format(base_url(), version, filename)


def latest_url(filename):
    return base_url() + "/latest/download/" + filename


def _is_cert_error(exc):
    return "CERTIFICATE_VERIFY_FAILED" in str(exc)


def _download_with_curl(url, destination, timeout):
    curl = shutil.which("curl")
    if not curl:
        return False
    proc = subprocess.run([curl, "-fsSL", "--max-time", str(timeout), "-o", destination, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # noqa: PLW1510
    return proc.returncode == 0


def download_file(url, destination, attempts=3, timeout=60):
    last_err = None
    for idx in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "uxyngraphar-instalador"})  # noqa: S310
            with urllib.request.urlopen(req, timeout=timeout) as resp, open(destination, "wb") as out:  # noqa: S310
                shutil.copyfileobj(resp, out)
            return
        except urllib.error.HTTPError as exc:
            exc.close()
            if exc.code == 404:
                raise InstallError("No existe {} (404). Comprueba que esa versión esté publicada y que el repositorio sea público.".format(url)) from None
            last_err = exc
        except (urllib.error.URLError, OSError) as exc:
            if _is_cert_error(exc):
                if _download_with_curl(url, destination, timeout):
                    return
                raise InstallError("Python no puede verificar los certificados HTTPS. En macOS ejecuta «Install Certificates.command» (carpeta Aplicaciones > Python 3.x) y repite el comando.") from None
            last_err = exc
        if idx + 1 < attempts:
            time.sleep(idx + 1)
    raise InstallError("No pude descargar {} ({}). Revisa tu conexión o el proxy (variable HTTPS_PROXY) y vuelve a intentarlo.".format(url, last_err))


def _gh_unavailable(output):
    text = output.lower()
    return any(s in text for s in ("gh auth login", "authentication", "http 401", "http 403", "could not resolve", "connection", "timeout", "network", "rate limit", "no such host", "dial tcp"))


def verify_provenance(path, version):
    """Verify GitHub build provenance attestation via `gh attestation verify`."""
    if os.environ.get("UXYNGRAPHAR_URL_BASE"):
        say("  Aviso: descarga desde UXYNGRAPHAR_URL_BASE, no desde las releases de GitHub: no compruebo la procedencia.", "aviso")
        return False
    if clave_version(version) < FIRST_ATTESTED:
        say("  La versión {} se publicó antes de las atestaciones de procedencia: solo se comprueba su huella SHA256.".format(version), "aviso")
        return False
    if OPTIONS["sin_firma"] or os.environ.get("UXYNGRAPHAR_SIN_FIRMA") == "1" or os.environ.get("UXYNGRAPHAR_NO_ATTESTATION") == "1":
        say("  Aviso: --sin-firma: no compruebo la procedencia, solo la huella SHA256.", "aviso")
        return False
    gh = shutil.which("gh")
    if not gh:
        say("  Aviso: sin la CLI de GitHub (gh) no puedo comprobar la procedencia de la descarga; solo su huella SHA256. Para la vía verificable, ver SECURITY.md del kit.", "aviso")
        return False
    try:
        proc = subprocess.run([gh, "attestation", "verify", path, "--repo", REPO], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, errors="replace", timeout=120)
    except (OSError, subprocess.SubprocessError) as exc:
        say("  Aviso: no pude ejecutar gh para comprobar la procedencia ({}); solo la huella SHA256.".format(exc), "aviso")
        return False
    if proc.returncode == 0:
        say("  Procedencia verificada: lo construyó el workflow de {}.".format(REPO), "ok")
        return True
    if _gh_unavailable(proc.stdout):
        say("  Aviso: gh no pudo consultar a GitHub (¿sin sesión o sin red?); solo compruebo la huella SHA256.", "aviso")
        return False
    raise InstallError("La atestación de procedencia de {} no corresponde a {}; no instalo nada.\n{}\nSi sabes lo que haces, --sin-firma instala sin comprobarla.".format(os.path.basename(path), REPO, proc.stdout.strip()[-1500:]))


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_checksums(path):
    sums = {}
    with open(path, encoding="utf-8") as stream:
        for line in stream:
            parts = line.strip().split()
            if len(parts) == 2 and re.match(r"^[0-9a-f]{64}$", parts[0]):
                sums[parts[1].lstrip("*")] = parts[0]
    return sums


def version_from_checksums(sums):
    for name in sums:
        match = re.match(r"^uxyngraphar-(\d+\.\d+\.\d+)\.zip$", name)
        if match:
            return match.group(1)
    return ""


def is_safe_zip_member(name, prefix):
    if not name.startswith(prefix) or "\\" in name or name.startswith("/") or ":" in name:
        return False
    parts = name.split("/")
    return ".." not in parts and "" not in parts[:-1]


def safe_extract(zip_path, destination, prefix):
    with zipfile.ZipFile(zip_path) as archive:
        infos = archive.infolist()
        if sum(item.file_size for item in infos) > MAX_UNZIP_BYTES:
            raise InstallError("El sistema descomprimido es demasiado grande; no lo instalo.")
        for info in infos:
            is_symlink = (info.external_attr >> 16) & 0o170000 == 0o120000
            if not is_safe_zip_member(info.filename, prefix) or is_symlink:
                raise InstallError("El sistema contiene una ruta no permitida ({}); no instalo nada.".format(info.filename))
        for info in infos:
            rel_path = info.filename[len(prefix):]
            if not rel_path or info.filename.endswith("/"):
                continue
            target = os.path.join(destination, *rel_path.split("/"))
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with archive.open(info) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)


# 1.x compatibility aliases
PYTHON_MINIMO, MARCA, BLOQUE_INI, BLOQUE_FIN = MIN_PYTHON, LAUNCHER_MARKER, PROFILE_START, PROFILE_END
VERSIONES_GUARDADAS, TAMANO_MAXIMO, ES_WINDOWS = KEPT_VERSIONS, MAX_UNZIP_BYTES, IS_WINDOWS
LINEA, FORMATO_MARCA, ARCHIVOS, CASA_DATOS = LINE_NAME, MARKER_FORMAT, FILES_HASH_NAME, HOME_DATA_ITEMS
CATALOGO_AUTOR, RESPALDOS_CASA, PRIMERA_ATESTADA, OPCIONES = AUTHOR_CATALOG_NAME, HOME_BACKUPS_LIMIT, FIRST_ATTESTED, OPTIONS
ErrorInstalacion, PASOS, MARCAS, MARCAS_ASCII, COLORES = InstallError, LOG_STEPS, BADGES, BADGES_ASCII, COLORS
color_activo, formatear, decir, fallo, preparar_consola = is_color_enabled, format_message, say, fail, prepare_console
problema_python, carpeta_home, home_propio, carpeta_bin = python_issue, home_dir, has_custom_home, bin_dir
parece_casa_kit = looks_like_kit_home
_casa_por_defecto, _casa_legada = _default_home, _legacy_home
url_base, url_de, url_ultima, descargar, verificar_procedencia = base_url, release_url, latest_url, download_file, verify_provenance
leer_sumas, version_de_sumas, ruta_segura, extraer_seguro = read_checksums, version_from_checksums, is_safe_zip_member, safe_extract

from .bootstrap_download_read import leer_huellas, archivos_alterados, comprobar_contenido, leer_marca, version_completa, huella_zip_publicada, coincide_con_publicada, es_legado, clave_version, versiones_guardadas, version_activa, escribir_atomico, apartar_legado, devolver_legado, limpiar_restos, entorno_motor, ejecutar_motor, prueba_de_humo, instalar_version  # noqa: E402, F401
from .bootstrap_download_dir import carpeta_catalogo_autor, sistemas_de_autor_en_versiones, _version_sistema, _ruta_libre, rescatar_catalogo, podar_versiones, respaldar_casa, restaurar_casa  # noqa: E402, F401
