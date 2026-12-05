#!/usr/bin/env python3
# One-line installer helper (standard library only, Python 3.6 compatible).
# Reading, verification, atomic install, and legacy stashing for bootstrap_download.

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

# <solo-repositorio>
from .bootstrap_download import (  # noqa: F401
    InstallError,
    bin_dir,
    download_file,
    read_checksums,
    release_url,
    safe_extract,
    say,
    sha256,
    verify_provenance,
)
# </solo-repositorio>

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


def read_hashes(path):
    hashes = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            parts = line.rstrip("\n").split("  ", 1)
            if len(parts) == 2 and re.match(r"^[0-9a-f]{64}$", parts[0]):
                hashes[parts[1]] = parts[0]
    return hashes


def altered_files(folder):
    """Files from ARCHIVOS.sha256 that are missing or changed, or None if absent."""
    manifest = os.path.join(folder, FILES_HASH_NAME)
    if not os.path.isfile(manifest):
        return None
    bad = []
    for rel, expected in sorted(read_hashes(manifest).items()):
        target = os.path.join(folder, *rel.split("/"))
        if not os.path.isfile(target) or sha256(target) != expected:
            bad.append(rel)
    return bad


def verify_contents(folder, version):
    for rel in ("motor/uxyngraphar.py", "motor/VERSION", "motor/cli.py", "motor/distribucion/arranque.py", FILES_HASH_NAME):
        if not os.path.isfile(os.path.join(folder, *rel.split("/"))):
            raise InstallError("Al sistema le falta {}; no lo instalo.".format(rel))
    with open(os.path.join(folder, "motor", "VERSION"), encoding="utf-8") as fh:
        found = fh.read().strip()
    if found != version:
        raise InstallError("El sistema dice ser la versi\u00f3n {} y se esperaba {}; no lo instalo.".format(found or "?", version))
    bad = altered_files(folder)
    if bad:
        raise InstallError("El sistema no coincide con su lista de huellas ({}); no lo instalo.".format(", ".join(bad[:5])))


def read_marker(folder):
    """Return completion marker dict for a valid version of this line, or None."""
    try:
        with open(os.path.join(folder, ".completa"), encoding="utf-8") as fh:
            marker = json.loads(fh.read())
    except (OSError, ValueError):
        return None
    if not isinstance(marker, dict) or marker.get("linea") != LINE_NAME or marker.get("version") != os.path.basename(folder):
        return None
    if not os.path.isfile(os.path.join(folder, "motor", "uxyngraphar.py")):
        return None
    return marker


def is_complete_version(folder):
    return read_marker(folder) is not None


def published_zip_hash(version, attempts=2, wait_seconds=15):
    """Return published SHA256 of the version zip from SHA256SUMS, or None."""
    zip_name = "uxyngraphar-{}.zip".format(version)
    work_dir = tempfile.mkdtemp(prefix=".sumas-")
    try:
        sums_path = os.path.join(work_dir, "SHA256SUMS")
        download_file(release_url(version, "SHA256SUMS"), sums_path, attempts=attempts, wait_seconds=wait_seconds)
        return read_checksums(sums_path).get(zip_name)
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


def matches_published(folder, version):
    """Return True if local marker matches published release zip (trusts local offline)."""
    marker = read_marker(folder)
    if not marker or not marker.get("sha256"):
        return False
    try:
        remote = published_zip_hash(version)
    except InstallError:
        say("  Aviso: no pude comprobar la release remota; uso la copia local de {}.".format(version), "aviso")
        return True
    if not remote:
        return False
    return remote == marker["sha256"]


def is_legacy(folder):
    """Return True if folder belongs to a legacy 1.0.0-1.2.4 installation."""
    if os.path.isfile(os.path.join(folder, "motor", "uxyngraphar.py")):
        return False
    return os.path.isfile(os.path.join(folder, ".completa")) or os.path.isfile(os.path.join(folder, "uxyngraphar.py"))


def version_key(ver):
    return tuple(int(part) for part in ver.split("."))


def stored_versions(home):
    root = os.path.join(home, "versiones")
    if not os.path.isdir(root):
        return []
    found = [v for v in os.listdir(root) if VERSION_RE.match(v) and is_complete_version(os.path.join(root, v))]
    return sorted(found, key=version_key)


def active_version(home):
    try:
        with open(os.path.join(home, "actual"), encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return ""


def atomic_write(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    os.replace(tmp, path)


def stash_legacy(home):
    """Move legacy versions from versiones/ to legado/ and return [(src, dst)]."""
    root = os.path.join(home, "versiones")
    moved = []
    for name in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        src = os.path.join(root, name)
        if not (VERSION_RE.match(name) and os.path.isdir(src) and is_legacy(src)):
            continue
        dst = os.path.join(home, "legado", name)
        idx = 1
        while os.path.exists(dst):
            idx += 1
            dst = os.path.join(home, "legado", "{}-{}".format(name, idx))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        try:
            shutil.move(src, dst)
        except OSError:
            continue
        moved.append((src, dst))
    if moved:
        say("  Versiones del legado apartadas en {}: {}.".format(
            os.path.join(home, "legado"), ", ".join(os.path.basename(o) for o, _ in moved)), "paso")
    return moved


def restore_legacy(moved):
    for src, dst in reversed(moved):
        if os.path.isdir(dst) and not os.path.exists(src):
            try:
                shutil.move(dst, src)
            except OSError:
                pass


def clean_leftovers(home):
    root = os.path.join(home, "versiones")
    for name in os.listdir(root) if os.path.isdir(root) else []:
        path = os.path.join(root, name)
        if name.endswith((".tmp", ".viejo")) or (VERSION_RE.match(name) and not is_complete_version(path) and not is_legacy(path)):
            shutil.rmtree(path, ignore_errors=True)
    for name in os.listdir(home):
        if name.startswith(".descarga-"):
            shutil.rmtree(os.path.join(home, name), ignore_errors=True)


def engine_env(home):
    return dict(
        os.environ,
        UXYNGRAPHAR_HOME=home,
        UXYNGRAPHAR_BIN=os.environ.get("UXYNGRAPHAR_BIN") or bin_dir(home),
        PYTHONIOENCODING="utf-8",
        PYTHONDONTWRITEBYTECODE="1",
    )


def run_engine(folder, home, *args):
    """Run motor/uxyngraphar.py of a specific version. Return (returncode, output)."""
    cli = os.path.join(folder, "motor", "uxyngraphar.py")
    try:
        proc = subprocess.run(
            [sys.executable, cli] + list(args),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            env=engine_env(home),
            timeout=300,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, str(exc)
    return proc.returncode, proc.stdout.decode("utf-8", "replace")


def smoke_test(folder, home, version):
    """Run _autocomprobar on the extracted version without mutating home."""
    code, output = run_engine(folder, home, "_autocomprobar")
    if code != 0 or ("ok " + version) not in output:
        raise InstallError(
            "La versi\u00f3n {} no pasa su comprobaci\u00f3n de arranque; no la activo:\n{}".format(
                version, output.strip()[-2000:]))


def install_version(home, version, force=False):
    """Download, verify, smoke-test, and install versiones/X.Y.Z. Return False if up to date."""
    from .bootstrap_download_dir import author_catalog_dir, author_systems_in_versions, rescue_catalog

    final_dir = os.path.join(home, "versiones", version)
    _, failures = rescue_catalog(home)
    if failures and os.path.exists(final_dir) and any(v == version for v, _, _ in author_systems_in_versions(home)):
        raise InstallError(
            "No pude poner a salvo los sistemas que escribiste dentro de {}: {}. No toco esa versi\u00f3n; "
            "mu\u00e9velos a {} y vuelve a intentarlo.".format(final_dir, "; ".join(failures), author_catalog_dir(home)))
    if is_complete_version(final_dir) and not force:
        if matches_published(final_dir, version):
            return False
        say("  La copia local de {} no coincide con la release publicada; la descargo de nuevo.".format(version), "aviso")
    os.makedirs(os.path.dirname(final_dir), exist_ok=True)
    work_dir = tempfile.mkdtemp(prefix=".descarga-", dir=home)
    tmp_dir = final_dir + ".tmp"
    try:
        zip_name = "uxyngraphar-{}.zip".format(version)
        say("  Descargando la versi\u00f3n {}...".format(version), "paso")
        sums_path = os.path.join(work_dir, "SHA256SUMS")
        download_file(release_url(version, "SHA256SUMS"), sums_path)
        sums = read_checksums(sums_path)
        if zip_name not in sums:
            raise InstallError("La lista de huellas (SHA256SUMS) no incluye {}; no instalo nada.".format(zip_name))
        zip_path = os.path.join(work_dir, zip_name)
        download_file(release_url(version, zip_name), zip_path)
        if sha256(zip_path) != sums[zip_name]:
            raise InstallError(
                "La descarga no coincide con su huella SHA256; no instalo nada. "
                "Vuelve a intentarlo y, si se repite, av\u00edsalo en el repositorio.")
        say("  Huella SHA256 verificada.", "ok")
        verify_provenance(zip_path, version)
        try:
            safe_extract(zip_path, tmp_dir, "uxyngraphar-{}/".format(version))
        except zipfile.BadZipFile:
            raise InstallError("El sistema descargado est\u00e1 da\u00f1ado; no instalo nada.") from None
        verify_contents(tmp_dir, version)
        smoke_test(tmp_dir, home, version)
        say("  Comprobaci\u00f3n de arranque superada.", "ok")
        marker = {
            "linea": LINE_NAME,
            "formato": MARKER_FORMAT,
            "version": version,
            "sha256": sums[zip_name],
            "instalada": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        atomic_write(os.path.join(tmp_dir, ".completa"), json.dumps(marker, indent=2) + "\n")
        old_dir = final_dir + ".viejo"
        if os.path.exists(final_dir):
            shutil.rmtree(old_dir, ignore_errors=True)
            os.replace(final_dir, old_dir)
        try:
            os.replace(tmp_dir, final_dir)
        except OSError:
            if os.path.exists(old_dir) and not os.path.exists(final_dir):
                os.replace(old_dir, final_dir)
            raise
        shutil.rmtree(old_dir, ignore_errors=True)
    except BaseException:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)
    return True


# 1.x compatibility aliases
PYTHON_MINIMO, MARCA, BLOQUE_INI, BLOQUE_FIN = MIN_PYTHON, LAUNCHER_MARKER, PROFILE_START, PROFILE_END
VERSIONES_GUARDADAS, TAMANO_MAXIMO, ES_WINDOWS = KEPT_VERSIONS, MAX_UNZIP_BYTES, IS_WINDOWS
LINEA, FORMATO_MARCA, ARCHIVOS, CASA_DATOS = LINE_NAME, MARKER_FORMAT, FILES_HASH_NAME, HOME_DATA_ITEMS
CATALOGO_AUTOR, RESPALDOS_CASA, PRIMERA_ATESTADA, OPCIONES = AUTHOR_CATALOG_NAME, HOME_BACKUPS_LIMIT, FIRST_ATTESTED, OPTIONS
leer_huellas, archivos_alterados, comprobar_contenido = read_hashes, altered_files, verify_contents
leer_marca, version_completa, coincide_con_publicada = read_marker, is_complete_version, matches_published
es_legado, clave_version, versiones_guardadas, version_activa = is_legacy, version_key, stored_versions, active_version
escribir_atomico, apartar_legado, devolver_legado, limpiar_restos = atomic_write, stash_legacy, restore_legacy, clean_leftovers
entorno_motor, ejecutar_motor, prueba_de_humo = engine_env, run_engine, smoke_test


def huella_zip_publicada(version, intentos=2, espera=15):
    return published_zip_hash(version, attempts=intentos, wait_seconds=espera)


def instalar_version(home, version, forzar=False):
    return install_version(home, version, force=forzar)
