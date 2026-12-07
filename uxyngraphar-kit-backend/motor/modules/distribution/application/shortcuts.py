# Desktop shortcuts for the uxyngraphar panel: app menu/Start, desktop, and dock/taskbar.
# Standard library only, Python 3.6 compatible, no import-time side effects.
# Created entries are recorded in instalacion.json ("accesos") for clean uninstall.

import ast
import os
import shutil
import subprocess
import sys

# <solo-repositorio>
from .bootstrap_download import IS_WINDOWS, LOG_STEPS, say  # noqa: F401
# </solo-repositorio>

SHORTCUT_MARKER = "uxyngraphar-acceso"
SHORTCUT_DESKTOP = "uxyngraphar.desktop"
SHORTCUT_TYPES = ("menu", "escritorio", "barra")
NON_INTERACTIVE_ENVS = ("CI", "GITHUB_ACTIONS", "GITLAB_CI", "BUILDKITE", "JENKINS_URL", "CLAUDECODE", "UXYNGRAPHAR_AGENTE")
DEFAULT_SHORTCUTS = {"menu": True, "escritorio": False, "barra": False}


def _sc_platform():
    return "windows" if os.name == "nt" else ("mac" if sys.platform == "darwin" else "linux")


def _sc_run(cmd):
    """Run a system command; return (returncode, stdout) or (127, '') if missing."""
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, errors="replace", timeout=30)
        return proc.returncode, proc.stdout
    except (OSError, subprocess.SubprocessError):
        return 127, ""


def _sc_is_gnome():
    return "GNOME" in os.environ.get("XDG_CURRENT_DESKTOP", "").upper() and bool(shutil.which("gsettings"))


def available_shortcuts():
    """Return available shortcut targets for the current OS with user-facing labels."""
    plat = _sc_platform()
    if plat == "windows":
        return [{"tipo": "menu", "etiqueta": "Men\u00fa Inicio", "posible": True, "nota": ""},
                {"tipo": "escritorio", "etiqueta": "Escritorio", "posible": True, "nota": ""},
                {"tipo": "barra", "etiqueta": "Barra de tareas", "posible": False,
                 "nota": "Windows no deja que un programa se ancle solo: abre el men\u00fa Inicio, haz clic derecho en "
                         "uxyngraphar y elige \u00abAnclar a la barra de tareas\u00bb."}]
    if plat == "mac":
        return [{"tipo": "menu", "etiqueta": "Aplicaciones (Launchpad)", "posible": True, "nota": ""},
                {"tipo": "escritorio", "etiqueta": "Escritorio", "posible": True, "nota": ""},
                {"tipo": "barra", "etiqueta": "Dock", "posible": True, "nota": "Para quitarlo del Dock, arr\u00e1stralo fuera."}]
    gnome = _sc_is_gnome()
    return [{"tipo": "menu", "etiqueta": "Men\u00fa de aplicaciones", "posible": True, "nota": ""},
            {"tipo": "escritorio", "etiqueta": "Escritorio", "posible": True, "nota": ""},
            {"tipo": "barra", "etiqueta": "Favoritos del dock (barra de tareas)", "posible": gnome,
             "nota": "" if gnome else "Tu escritorio no permite anclarlo autom\u00e1ticamente: busca uxyngraphar en el men\u00fa de "
                                      "aplicaciones y elige \u00abA\u00f1adir a favoritos\u00bb o \u00abAnclar\u00bb."}]


def _sc_pythonw():
    if os.name == "nt":
        pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        if os.path.isfile(pythonw):
            return pythonw
    return sys.executable


def _sc_icon(home):
    """Copy the active version's PNG icon into home so it survives version pruning."""
    dst = os.path.join(home, "icono.png")
    try:
        with open(os.path.join(home, "actual"), encoding="utf-8") as fh:
            version = fh.read().strip()
        # Desde 1.9.7 el icono vive en la carpeta propia del frontend; versiones anteriores lo traían en motor/web.
        src = os.path.join(home, "versiones", version, "uxyngraphar-kit-frontend", "icono.png")
        if not os.path.isfile(src):
            src = os.path.join(home, "versiones", version, "motor", "web", "icono.png")
        if os.path.isfile(src):
            shutil.copyfile(src, dst)
    except OSError:
        pass
    return dst if os.path.isfile(dst) else ""


def _sc_quote(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("`", "\\`").replace("$", "\\$") + '"'


def _sc_desktop_text(launcher, icon):
    lines = [
        "[Desktop Entry]", "# " + SHORTCUT_MARKER, "Type=Application", "Name=uxyngraphar",
        "Comment=Panel de sistemas de gobernanza para tus proyectos",
        "Exec={} {} panel".format(_sc_quote(sys.executable), _sc_quote(launcher)),
        "Terminal=false", "Categories=Development;Utility;", "StartupNotify=true",
    ]
    if icon:
        lines.append("Icon=" + icon)
    return "\n".join(lines) + "\n"


def _sc_linux_apps_dir():
    data_home = os.environ.get("XDG_DATA_HOME") or os.path.join(os.path.expanduser("~"), ".local", "share")
    return os.path.join(data_home, "applications")


def _sc_desktop_dir():
    override = os.environ.get("XDG_DESKTOP_DIR")
    if override:
        return os.path.expanduser(override)
    if _sc_platform() == "linux":
        code, out = _sc_run(["xdg-user-dir", "DESKTOP"])
        if code == 0 and out.strip() and out.strip() != os.path.expanduser("~"):
            return out.strip()
    for name in ("Desktop", "Escritorio"):
        path = os.path.join(os.path.expanduser("~"), name)
        if os.path.isdir(path):
            return path
    return os.path.join(os.path.expanduser("~"), "Desktop")


def _sc_write(path, text, executable=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    if executable:
        os.chmod(path, 0o755)  # noqa: S103 - user launcher and desktop shortcuts


def _sc_favorites():
    code, out = _sc_run(["gsettings", "get", "org.gnome.shell", "favorite-apps"])
    if code != 0:
        return None
    text = out.strip()
    if text.startswith("@as"):
        text = text[3:].strip()
    try:
        items = ast.literal_eval(text)
    except (ValueError, SyntaxError):
        return None
    return [str(x) for x in items] if isinstance(items, (list, tuple)) else None


def _sc_set_favorites(items):
    return _sc_run(["gsettings", "set", "org.gnome.shell", "favorite-apps", str(list(items))])[0] == 0


def _sc_linux(home, launcher, types, created, warnings):
    text = _sc_desktop_text(launcher, _sc_icon(home))
    if "menu" in types or "barra" in types:
        path = os.path.join(_sc_linux_apps_dir(), SHORTCUT_DESKTOP)
        _sc_write(path, text, executable=True)
        created.append({"tipo": "menu", "ruta": path})
        _sc_run(["update-desktop-database", _sc_linux_apps_dir()])
    if "escritorio" in types:
        path = os.path.join(_sc_desktop_dir(), SHORTCUT_DESKTOP)
        _sc_write(path, text, executable=True)
        _sc_run(["gio", "set", path, "metadata::trusted", "true"])
        created.append({"tipo": "escritorio", "ruta": path})
    if "barra" in types:
        favs = _sc_favorites() if _sc_is_gnome() else None
        if favs is None:
            warnings.append("No pude anclarlo al dock: b\u00fascalo en el men\u00fa de aplicaciones y elige \u00abA\u00f1adir a favoritos\u00bb.")
        elif SHORTCUT_DESKTOP not in favs and not _sc_set_favorites(favs + [SHORTCUT_DESKTOP]):
            warnings.append("GNOME no acept\u00f3 el cambio de favoritos; a\u00f1\u00e1delo desde el men\u00fa de aplicaciones.")
        else:
            created.append({"tipo": "barra", "favorito": SHORTCUT_DESKTOP})


def _sc_powershell_lnk(dest_ps, target, arguments):
    def ps_quote(text):
        return "'" + text.replace("'", "''") + "'"
    script = (
        "$d = {}; New-Item -ItemType Directory -Force -Path (Split-Path $d) | Out-Null; "
        "$s = (New-Object -ComObject WScript.Shell).CreateShortcut($d); $s.TargetPath = {}; $s.Arguments = {}; "
        "$s.Description = 'Panel de uxyngraphar'; $s.Save(); Write-Output $d"
    ).format(dest_ps, ps_quote(target), ps_quote(arguments))
    return _sc_run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script])


def _sc_windows(launcher, types, created, warnings):
    arguments = '"{}" panel'.format(launcher)
    targets = {
        "menu": "Join-Path ([Environment]::GetFolderPath('Programs')) 'uxyngraphar.lnk'",
        "escritorio": "Join-Path ([Environment]::GetFolderPath('Desktop')) 'uxyngraphar.lnk'",
    }
    for kind in ("menu", "escritorio"):
        if kind in types:
            code, out = _sc_powershell_lnk("(" + targets[kind] + ")", _sc_pythonw(), arguments)
            if code == 0 and out.strip():
                created.append({"tipo": kind, "ruta": out.strip().splitlines()[-1]})
            else:
                warnings.append("No pude crear el acceso directo ({}).".format(kind))
    if "barra" in types:
        warnings.append("Para anclarlo a la barra de tareas: men\u00fa Inicio, clic derecho en uxyngraphar, \u00abAnclar a la barra de tareas\u00bb.")


def _sc_mac(home, launcher, types, created, warnings):
    app = os.path.join(os.path.expanduser("~"), "Applications", "uxyngraphar.app")
    if types:
        _sc_write(
            os.path.join(app, "Contents", "MacOS", "uxyngraphar"),
            "#!/bin/sh\n# {}\nexec {} {} panel\n".format(SHORTCUT_MARKER, _sc_quote(sys.executable), _sc_quote(launcher)),
            executable=True,
        )
        _sc_write(
            os.path.join(app, "Contents", "Info.plist"),
            '<?xml version="1.0" encoding="UTF-8"?>\n<plist version="1.0"><dict>'
            "<key>CFBundleName</key><string>uxyngraphar</string><key>CFBundleExecutable</key><string>uxyngraphar</string>"
            "<key>CFBundleIdentifier</key><string>dev.uxlelmar.uxyngraphar</string>"
            "<key>CFBundlePackageType</key><string>APPL</string></dict></plist>\n",
        )
        created.append({"tipo": "menu", "ruta": app})
    if "escritorio" in types:
        link = os.path.join(_sc_desktop_dir(), "uxyngraphar.app")
        os.makedirs(os.path.dirname(link), exist_ok=True)
        if not os.path.lexists(link):
            os.symlink(app, link)
        created.append({"tipo": "escritorio", "ruta": link})
    if "barra" in types:
        entry = (
            "<dict><key>tile-data</key><dict><key>file-data</key><dict><key>_CFURLString</key><string>{}</string>"
            "<key>_CFURLStringType</key><integer>0</integer></dict></dict></dict>"
        ).format(app)
        if _sc_run(["defaults", "write", "com.apple.dock", "persistent-apps", "-array-add", entry])[0] == 0:
            _sc_run(["killall", "Dock"])
            created.append({"tipo": "barra", "dock": app})
        else:
            warnings.append("No pude a\u00f1adirlo al Dock: arr\u00e1stralo desde la carpeta Aplicaciones.")


def create_shortcuts(home, launcher, types, record):
    """Create requested shortcuts and record them in record['accesos']. Return warnings."""
    types = [t for t in types if t in SHORTCUT_TYPES]
    created, warnings = [], []
    try:
        plat = _sc_platform()
        if plat == "windows":
            _sc_windows(launcher, types, created, warnings)
        elif plat == "mac":
            _sc_mac(home, launcher, types, created, warnings)
        else:
            _sc_linux(home, launcher, types, created, warnings)
    except OSError as exc:
        warnings.append("No pude crear todos los accesos directos: {}".format(exc))
    record["accesos"] = record.get("accesos", []) + created
    return warnings


def _sc_is_ours(path):
    if path.endswith(".lnk") or os.path.islink(path):
        return True
    target = os.path.join(path, "Contents", "MacOS", "uxyngraphar") if path.endswith(".app") else path
    try:
        with open(target, encoding="utf-8", errors="replace") as fh:
            return SHORTCUT_MARKER in fh.read(2000)
    except OSError:
        return False


def remove_shortcuts(record):
    """Remove shortcuts recorded in record['accesos'] created by uxyngraphar. Return warnings."""
    warnings = []
    for item in record.get("accesos", []):
        path = item.get("ruta", "")
        if path and os.path.lexists(path) and _sc_is_ours(path):
            if os.path.isdir(path) and not os.path.islink(path):
                shutil.rmtree(path, ignore_errors=True)
            else:
                os.remove(path)
        if item.get("favorito"):
            favs = _sc_favorites()
            if favs and item["favorito"] in favs:
                _sc_set_favorites([f for f in favs if f != item["favorito"]])
        if item.get("dock"):
            warnings.append("Si sigue en el Dock, arr\u00e1stralo fuera para quitarlo.")
    record["accesos"] = []
    return warnings


def open_terminal():
    """Return the user's controlling terminal for interactive prompts, or None if headless."""
    if any(str(os.environ.get(v, "")).strip().lower() not in ("", "0", "false") for v in NON_INTERACTIVE_ENVS):
        return None
    try:
        if not sys.stdout.isatty():
            return None
        return open("CONIN$" if IS_WINDOWS else "/dev/tty", "r", encoding="utf-8", errors="replace")
    except (OSError, AttributeError, ValueError):
        return None


def ask_yes_no(terminal, prompt, default):
    sys.stdout.write("{} [{}] ".format(prompt, "S/n" if default else "s/N"))
    sys.stdout.flush()
    answer = (terminal.readline() or "").strip().lower()
    LOG_STEPS.append("{} {}".format(prompt, answer or ("s" if default else "n")))
    if not answer:
        return default
    return answer in ("s", "si", "s\u00ed", "y", "yes")


def choose_shortcuts(requested):
    """Return shortcuts to create from CLI flags or interactive prompt, or None if headless."""
    if requested is not None:
        return requested
    terminal = open_terminal()
    if terminal is None:
        return None
    chosen = []
    with terminal:
        say("\nAccesos directos para abrir el panel sin usar la terminal:", "seccion")
        for item in available_shortcuts():
            if not item["posible"]:
                say("  " + item["nota"], "paso")
                continue
            label = ("  \u00bfCrear acceso directo en {}?".format(item["etiqueta"])
                     if item["tipo"] != "barra" else "  \u00bfAnclarlo a {}?".format(item["etiqueta"]))
            if ask_yes_no(terminal, label, DEFAULT_SHORTCUTS[item["tipo"]]):
                chosen.append(item["tipo"])
    return chosen


def apply_shortcuts(home, launcher, types, record):
    if not types:
        return
    for warning in create_shortcuts(home, launcher, types, record):
        say("  " + warning, "aviso")
    done = sorted({a["tipo"] for a in record.get("accesos", [])})
    if done:
        say("  Accesos directos creados: {}.".format(", ".join(done)), "ok")


# 1.x compatibility aliases
ES_WINDOWS, PASOS, decir = IS_WINDOWS, LOG_STEPS, say
ACCESO_MARCA, ACCESO_DESKTOP, ACCESO_TIPOS = SHORTCUT_MARKER, SHORTCUT_DESKTOP, SHORTCUT_TYPES
ENTORNOS_SIN_PERSONA, DEFECTO_ACCESOS = NON_INTERACTIVE_ENVS, DEFAULT_SHORTCUTS
_acc_sistema, _acc_ejecutar, _acc_gnome = _sc_platform, _sc_run, _sc_is_gnome
_acc_python_sin_consola, _acc_icono, _acc_entre_comillas = _sc_pythonw, _sc_icon, _sc_quote
_acc_texto_desktop, _acc_aplicaciones_linux, _acc_escritorio = _sc_desktop_text, _sc_linux_apps_dir, _sc_desktop_dir
_acc_escribir, _acc_favoritos, _acc_poner_favoritos = _sc_write, _sc_favorites, _sc_set_favorites
_acc_linux, _acc_powershell_lnk, _acc_windows, _acc_mac = _sc_linux, _sc_powershell_lnk, _sc_windows, _sc_mac
_acc_es_nuestro = _sc_is_ours
accesos_disponibles, crear_accesos, quitar_accesos = available_shortcuts, create_shortcuts, remove_shortcuts
abrir_terminal, preguntar_si, elegir_accesos, aplicar_accesos = open_terminal, ask_yes_no, choose_shortcuts, apply_shortcuts
