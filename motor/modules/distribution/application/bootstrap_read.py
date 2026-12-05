"""Bootstrap installation registry, version activation, rollback, and installer entrypoint."""

import argparse
import json
import os
import subprocess
import sys
import time

# <solo-repositorio>
from .bootstrap_download import *  # noqa: F401,F403
from .shortcuts import *  # noqa: F401,F403
# </solo-repositorio>


def read_registry(home):
    try:
        with open(os.path.join(home, "instalacion.json"), encoding="utf-8") as stream:
            return json.load(stream)
    except (OSError, ValueError):
        return {}


class InstallLock(object):
    """Prevent concurrent installations in the same home directory (stale after 15 minutes)."""

    def __init__(self, home):
        self.ruta = os.path.join(home, ".instalando")

    def __enter__(self):
        for _ in range(2):
            try:
                os.close(os.open(self.ruta, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                return self
            except FileExistsError:
                if time.time() - os.path.getmtime(self.ruta) < 900:
                    raise InstallError("Hay otra instalación de uxyngraphar en curso. Espera a que termine (o borra {} si no es así).".format(self.ruta)) from None
                os.remove(self.ruta)
        raise InstallError("No pude crear {}.".format(self.ruta))

    def __exit__(self, *_):
        try:
            os.remove(self.ruta)
        except OSError:
            pass


def can_open_panel():
    """Return True when an interactive human session with desktop GUI is available."""
    if any(str(os.environ.get(var, "")).strip().lower() not in ("", "0", "false") for var in ENTORNOS_SIN_PERSONA):
        return False
    try:
        if not sys.stdout.isatty():
            return False
    except (AttributeError, ValueError):
        return False
    return IS_WINDOWS or sys.platform == "darwin" or bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def save_welcome_state(home, data):
    """Write `ultima-instalacion.json` for the panel welcome screen."""
    payload = dict(data, pasos=list(LOG_STEPS))
    escribir_atomico(os.path.join(home, "ultima-instalacion.json"), json.dumps(payload, indent=2, ensure_ascii=True) + "\n")


def open_panel(home):
    """Launch the panel in welcome mode using the newly installed launcher."""
    try:
        with open(os.path.join(home, "ultima-instalacion.json"), encoding="utf-8") as stream:
            launcher = json.load(stream).get("lanzador", "")
    except (OSError, ValueError):
        launcher = ""
    if not launcher or not os.path.isfile(launcher):
        return 0
    say("\nAbriendo el panel de uxyngraphar en tu navegador para terminar la configuración...", "paso")
    try:
        return subprocess.call([sys.executable, launcher, "panel", "--bienvenida"])
    except KeyboardInterrupt:
        return 0


def write_registry(home, registry):
    escribir_atomico(os.path.join(home, "instalacion.json"), json.dumps(registry, indent=2, ensure_ascii=True) + "\n")


def _rollback_activation(home, prev_active, backup_dir):
    launchers = read_registry(home).get("lanzadores", [])
    if restore_home(home, backup_dir) and launchers:
        registry = read_registry(home)
        registry["lanzadores"] = sorted(set(registry.get("lanzadores", []) + launchers))
        write_registry(home, registry)
    active_file = os.path.join(home, "actual")
    if prev_active:
        escribir_atomico(active_file, prev_active + "\n")
    elif os.path.exists(active_file):
        os.remove(active_file)


def _smoke_test_launcher(launcher, version):
    proc = subprocess.run(
        [sys.executable, launcher, "version"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
        env=dict(os.environ, PYTHONIOENCODING="utf-8"),
        universal_newlines=True, encoding="utf-8", errors="replace",
    )
    if proc.returncode != 0 or "uxyngraphar " + version not in proc.stdout:
        raise InstallError("La versión {} quedó instalada pero el comando no responde:\n{}".format(version, proc.stdout.strip()[-2000:]))


def activate_version(home, version, launcher=""):
    """Atomically activate an installed version with home backup, migration, and rollback on failure."""
    folder = os.path.join(home, "versiones", version)
    if not version_completa(folder):
        raise InstallError("La versión {} no está guardada completa en {}.".format(version, folder))
    prev_active = version_activa(home)
    prev_valid = prev_active if version_completa(os.path.join(home, "versiones", prev_active or "-")) else ""
    backup_dir = backup_home(home)
    try:
        code, output = ejecutar_motor(folder, home, "_casa", "migrar")
        if code != 0:
            if code == INCOMPATIBLE_DATA:
                raise InstallError("La versión {} no entiende los datos de esta instalación (son de una versión más nueva) y no hay un respaldo compatible:\n{}".format(version, output.strip()[-2000:]))
            raise InstallError("La versión {} no pudo preparar los datos de la instalación:\n{}".format(version, output.strip()[-2000:]))
        escribir_atomico(os.path.join(home, "actual"), version + "\n")
        code, output = ejecutar_motor(folder, home, "version")
        if code != 0 or "uxyngraphar " + version not in output:
            raise InstallError("La versión {} no responde tras activarla:\n{}".format(version, output.strip()[-2000:]))
        if launcher:
            _smoke_test_launcher(launcher, version)
    except BaseException:
        _rollback_activation(home, prev_active, backup_dir)
        raise
    registry = read_registry(home)
    if prev_valid and prev_valid != version:
        registry["anterior"] = prev_valid
    registry["ultima_buena"] = version
    write_registry(home, registry)
    return registry


def install_kit(version, no_path=False, with_panel=False, shortcuts=None, repair=False):
    home = home_dir()
    say("uxyngraphar {} -> {}".format(version, home), "titulo")
    os.makedirs(home, exist_ok=True)
    with InstallLock(home):
        parked = apartar_legado(home)
        previous = version_activa(home)
        from_legacy = bool(previous) and previous in [os.path.basename(src) for src, _ in parked]
        try:
            limpiar_restos(home)
            fresh = instalar_version(home, version, forzar=repair)
            if not fresh:
                say("  La versión {} ya estaba descargada y verificada.".format(version), "ok")
            registry = read_registry(home)
            launcher, files = create_launchers(home, registry)
            registry["lanzadores"] = sorted(set(registry.get("lanzadores", []) + files))
            registry["python"] = sys.executable
            write_registry(home, registry)
            registry = activate_version(home, version, launcher)
        except BaseException:
            if version_activa(home) != version:
                devolver_legado(parked)
            raise
        say("  Versión {} activa y comprobada.".format(version), "ok")
        path_pending = with_panel and not no_path and not is_in_path(bin_dir(home))
        path_notice = "" if no_path or path_pending else ensure_path(home, registry)
        write_registry(home, registry)
        prune_versions(home, [version, registry.get("anterior"), registry.get("ultima_buena")])
    command = "uxyngraphar" if (IS_WINDOWS or path_notice or is_in_path(os.path.dirname(launcher))) else launcher
    asked_shortcuts = False
    if shortcuts is not None or not previous:
        kinds = elegir_accesos(shortcuts)
        if kinds is not None:
            asked_shortcuts = True
            aplicar_accesos(home, launcher, kinds, registry)
            escribir_atomico(os.path.join(home, "instalacion.json"), json.dumps(registry, indent=2, ensure_ascii=True) + "\n")
    save_welcome_state(home, {
        "version": version, "anterior": previous, "lanzador": launcher, "comando": command,
        "path_pendiente": path_pending, "sin_path": no_path, "accesos_preguntados": asked_shortcuts,
        "desde_legado": from_legacy,
    })
    if repair:
        say("\nListo: uxyngraphar {} reparado (descargado de nuevo, comprobado y activo).".format(version), "ok")
        return NO_CHANGES
    if previous == version and not from_legacy:
        say("\nYa tenías uxyngraphar {}: no hay nada que actualizar.".format(version), "ok")
        say("El panel sigue disponible cuando lo necesites:  {}".format(command))
        return NO_CHANGES
    prev_label = "{} del legado".format(previous) if from_legacy else previous
    say("\nListo: uxyngraphar {} {}.".format(version, "activo (antes {})".format(prev_label) if previous else "instalado"), "ok")
    if path_notice:
        say(path_notice, "aviso")
    if from_legacy:
        say("Tus proyectos con la instalación del legado siguen como estaban. Migra cada uno desde el panel o con:  {} migrar --repo RUTA  (primero simula; --aplicar migra con respaldo).".format(command))
        return 0
    if previous:
        say("Tus repos siguen como estaban. Para actualizar sus sistemas:  {} actualizar --repo RUTA  (o desde el panel).".format(command))
        say("Si algo no va bien:  {} reparar   o vuelve a la anterior con  {} usar {}".format(command, command, previous))
        return 0
    say("\nQué sigue: abre el panel con  {}  (es el único comando que necesitas).\nDesde ahí eliges sistemas de gobernanza y los instalas, actualizas o quitas en tus repos.".format(command), "seccion")
    shell = "powershell" if IS_WINDOWS else os.path.basename(os.environ.get("SHELL", "bash")) or "bash"
    if shell in ("bash", "zsh", "fish", "powershell"):
        profile = {"bash": "~/.bashrc", "zsh": "~/.zshrc", "fish": "~/.config/fish/config.fish", "powershell": "$PROFILE"}[shell]
        say("Autocompletado de la terminal (opcional):  {} completado {} >> {}".format(command, shell, profile))
    return 0


def main(argv=None):
    prepare_console()
    localize_argparse()
    parser = argparse.ArgumentParser(prog="instalar-uxyngraphar", description="Instala o actualiza la herramienta uxyngraphar en este equipo.")
    parser.add_argument("--version", default="", help="versión concreta (X.Y.Z); por defecto la de este instalador")
    parser.add_argument("--sin-path", "--no-path", dest="sin_path", action="store_true", help="no tocar el PATH ni los archivos de inicio de la terminal")
    parser.add_argument("--consola", "--console", dest="consola", action="store_true", help="todo en la terminal: no abrir el panel del navegador al terminar")
    parser.add_argument("--sin-firma", "--no-attestation", dest="sin_firma", action="store_true", help="no comprobar la procedencia de la descarga con gh attestation verify (solo la huella SHA256)")
    parser.add_argument("--accesos", "--shortcuts", dest="accesos", default=None, help="accesos directos sin preguntar, separados por comas: menu,escritorio,barra")
    parser.add_argument("--sin-accesos", "--no-shortcuts", dest="sin_accesos", action="store_true", help="no crear accesos directos ni preguntar por ellos")
    parser.add_argument("--reparar", "--repair", dest="reparar", action="store_true", help="vuelve a descargar y comprobar la versión aunque ya esté instalada y rehace el comando")
    args = parser.parse_args(argv)
    OPTIONS["sin_firma"] = args.sin_firma
    shortcuts = None
    if args.sin_accesos or os.environ.get("UXYNGRAPHAR_SIN_ACCESOS") or os.environ.get("UXYNGRAPHAR_NO_SHORTCUTS"):
        shortcuts = []
    elif args.accesos is not None:
        shortcuts = [item.strip() for item in args.accesos.split(",") if item.strip()]
        invalid = [item for item in shortcuts if item not in ACCESO_TIPOS]
        if invalid:
            fail("Accesos no válidos: {}. Usa: {}.".format(", ".join(invalid), ",".join(ACCESO_TIPOS)))
            return 2
    issue = python_issue()
    if issue:
        fail(issue)
        return 1
    version = (args.version or VERSION).strip().lstrip("v")
    if version.startswith("__"):
        fail("Esta copia del instalador es la del repositorio y no lleva versión fija: indica una con --version X.Y.Z.")
        return 2
    if not VERSION_RE.match(version):
        fail("Versión no válida: «{}». Usa el formato X.Y.Z (por ejemplo --version 1.0.0).".format(version))
        return 2
    with_panel = not args.consola and not os.environ.get("UXYNGRAPHAR_CONSOLA") and not os.environ.get("UXYNGRAPHAR_CONSOLE") and can_open_panel()
    try:
        code = install_kit(version, args.sin_path or bool(os.environ.get("UXYNGRAPHAR_SIN_PATH") or os.environ.get("UXYNGRAPHAR_NO_PATH")), with_panel, shortcuts, args.reparar)
        if code == NO_CHANGES:
            return 0
        return open_panel(home_dir()) if code == 0 and with_panel else code
    except InstallError as exc:
        fail(str(exc))
        return 1
    except KeyboardInterrupt:
        fail("Cancelado. No quedó nada a medias: la versión anterior (si había) sigue activa.")
        return 130


# 1.x compatibility aliases
Candado = InstallLock
leer_registro, puede_abrir_panel, guardar_bienvenida, abrir_panel = read_registry, can_open_panel, save_welcome_state, open_panel
escribir_registro, _volver, _probar_lanzador, activar_version = write_registry, _rollback_activation, _smoke_test_launcher, activate_version


def instalar(version, sin_path=False, con_panel=False, accesos=None, reparar=False):
    return install_kit(version, no_path=sin_path, with_panel=con_panel, shortcuts=accesos, repair=reparar)


from .bootstrap import (  # noqa: E402, F401
    INCOMPATIBLE_DATA,
    NO_CHANGES,
    create_launchers,
    ensure_path,
    is_in_path,
    localize_argparse,
)
from .bootstrap_download_read import escribir_atomico  # noqa: E402, F401
