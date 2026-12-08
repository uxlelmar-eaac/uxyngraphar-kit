"""Bootstrap launcher generation, PATH/profile management, and argparse localization helpers."""

import argparse
import os
import sys

from .bootstrap_download import *  # noqa: F401,F403
from .shortcuts import *  # noqa: F401,F403

ARGPARSE_TRANSLATIONS = {
    "usage: ": "uso: ",
    "positional arguments": "argumentos",
    "options": "opciones",
    "optional arguments": "opciones",
    "show this help message and exit": "muestra esta ayuda y termina",
    "show program's version number and exit": "muestra la versión y termina",
    "the following arguments are required: %s": "faltan argumentos obligatorios: %s",
    "unrecognized arguments: %s": "opciones o argumentos no reconocidos: %s",
    "invalid choice: %(value)r (choose from %(choices)s)": "valor no válido: %(value)r (elige entre %(choices)s)",
    "invalid choice: %(value)r, maybe you meant %(closest)r?": "valor no válido: %(value)r; ¿quisiste decir %(closest)r?",
    "argument %(argument_name)s: %(message)s": "%(argument_name)s: %(message)s",
    "expected one argument": "falta su valor",
    "expected at most one argument": "admite como mucho un valor",
    "expected at least one argument": "necesita al menos un valor",
    "invalid %(type)s value: %(value)r": "valor no válido (%(type)s): %(value)r",
    "ambiguous option: %(option)s could match %(matches)s": "opción ambigua: %(option)s puede ser %(matches)s",
    "not allowed with argument %s": "no se puede usar junto con %s",
    "one of the arguments %s is required": "falta uno de estos argumentos: %s",
    "ignored explicit argument %r": "valor no admitido: %r",
    "unexpected option string: %s": "opción inesperada: %s",
    "%(prog)s: error: %(message)s\n": "%(prog)s: error: %(message)s\n",
}
ARGPARSE_TRANSLATIONS_PLURAL = {
    "expected %s argument": "necesita %s valor",
    "expected %s arguments": "necesita %s valores",
}


def _translate_argparse_msg(text):
    return ARGPARSE_TRANSLATIONS.get(text, text)


def _translate_argparse_plural(singular_msg, plural_msg, count):
    text = singular_msg if count == 1 else plural_msg
    return ARGPARSE_TRANSLATIONS_PLURAL.get(text, text)


def localize_argparse():
    """Patch argparse gettext hooks to Spanish (usage, help, and validation errors)."""
    argparse._ = _translate_argparse_msg
    argparse.ngettext = _translate_argparse_plural
    if not getattr(argparse.ArgumentError.__str__, "_uxyngraphar", False):
        original = argparse.ArgumentError.__str__

        def _str(self):
            text = original(self)
            return text[len("argument "):] if text.startswith("argument ") and self.argument_name else text

        _str._uxyngraphar = True
        argparse.ArgumentError.__str__ = _str


LAUNCHER_TEMPLATE = '''#!__PYTHON__
# __MARCA__: lo creó el instalador de uxyngraphar. Se quita con «uxyngraphar desinstalar».
import json
import os
import runpy
import sys

HOME = __HOME__


def _casa_por_defecto():
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
        return os.path.join(base, "uxyngraphar-local")
    return os.path.join(os.path.expanduser("~"), ".uxyngraphar-local")


def _casa_legada():
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
        return os.path.join(base, "uxyngraphar")
    return os.path.join(os.path.expanduser("~"), ".uxyngraphar")


def _parece_casa(path):
    if not path or not os.path.isdir(path):
        return False
    for nombre in ("versiones", "actual", "casa.json", "instalacion.json"):
        if os.path.exists(os.path.join(path, nombre)):
            return True
    return False


def _resolver_home(home):
    """Si el lanzador aún apunta a ~/.uxyngraphar (casa legada), pasa a ~/.uxyngraphar-local."""
    legado = _casa_legada()
    nuevo = _casa_por_defecto()
    if os.path.normcase(os.path.abspath(home)) != os.path.normcase(os.path.abspath(legado)):
        return home
    if os.path.isdir(nuevo):
        return nuevo
    if _parece_casa(legado):
        try:
            os.rename(legado, nuevo)
            return nuevo
        except OSError:
            return home
    return home


def _leer(raiz, nombre):
    try:
        with open(os.path.join(raiz, nombre), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def _cli(raiz, version):
    """motor/uxyngraphar.py de una versión completa de esta línea, o cadena vacía."""
    if not version:
        return ""
    carpeta = os.path.join(raiz, "versiones", version)
    try:
        with open(os.path.join(carpeta, ".completa"), encoding="utf-8") as f:
            marca = json.load(f)
    except (OSError, ValueError):
        return ""
    cli = os.path.join(carpeta, "motor", "uxyngraphar.py")
    if not isinstance(marca, dict) or marca.get("version") != version or not os.path.isfile(cli):
        return ""
    return cli


def _clave(v):
    try:
        return tuple(int(x) for x in v.split("."))
    except ValueError:
        return ()


def main():
    home = _resolver_home(HOME)
    activa = _leer(home, "actual").strip()
    cli = _cli(home, activa)
    if not cli:
        try:
            registro = json.loads(_leer(home, "instalacion.json") or "{}")
        except ValueError:
            registro = {}
        try:
            guardadas = sorted(os.listdir(os.path.join(home, "versiones")), key=_clave, reverse=True)
        except OSError:
            guardadas = []
        for v in [registro.get("ultima_buena"), registro.get("anterior")] + guardadas:
            cli = _cli(home, v)
            if cli:
                sys.stderr.write("Aviso: la versión activa de uxyngraphar ({}) no está completa; uso la {}. "
                                 "Ejecuta «uxyngraphar reparar» para dejarla bien.\\n".format(activa or "?", v))
                break
    if not cli:
        sys.stderr.write("uxyngraphar no está bien instalado en " + home + ". Vuelve a ejecutar el comando de instalación "
                         "de una línea: repara la herramienta sin tocar tus proyectos.\\n")
        return 1
    if os.path.normcase(os.path.abspath(home)) != os.path.normcase(os.path.abspath(_casa_por_defecto())):
        os.environ["UXYNGRAPHAR_HOME"] = home
    os.environ["UXYNGRAPHAR_LANZADOR"] = os.path.abspath(__file__)
    sys.argv[0] = cli
    runpy.run_path(cli, run_name="__main__")
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''


def _render_launcher(home):
    python_exe = sys.executable if " " not in sys.executable else "/usr/bin/env python3"
    return LAUNCHER_TEMPLATE.replace("__PYTHON__", python_exe).replace("__MARCA__", LAUNCHER_MARKER).replace("__HOME__", repr(home))


def is_our_launcher(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as stream:
            return LAUNCHER_MARKER in stream.read(2000)
    except OSError:
        return False


def create_launchers(home, registry=None):
    """Write the `uxyngraphar` launcher and refresh any previously created launchers owned by us."""
    target_bin = bin_dir(home)
    os.makedirs(target_bin, exist_ok=True)
    if IS_WINDOWS:
        launcher = os.path.join(target_bin, "uxyngraphar-lanzador.py")
        escribir_atomico(launcher, _render_launcher(home))
        cmd = os.path.join(target_bin, "uxyngraphar.cmd")
        escribir_atomico(cmd, "@rem {} (generado; no se guarda en el repositorio)\r\n@\"{}\" \"{}\" %*\r\n@exit /b %ERRORLEVEL%\r\n".format(LAUNCHER_MARKER, sys.executable, launcher))
        return launcher, [launcher, cmd]
    launcher = os.path.join(target_bin, "uxyngraphar")
    if os.path.exists(launcher) and not is_our_launcher(launcher):
        launcher = os.path.join(home, "bin", "uxyngraphar")
        say("  Aviso: ya existe otro programa llamado uxyngraphar en {}; no lo toco. El comando queda en {}.".format(target_bin, launcher), "aviso")
        os.makedirs(os.path.dirname(launcher), exist_ok=True)
    escribir_atomico(launcher, _render_launcher(home))
    os.chmod(launcher, 0o755)  # noqa: S103
    for other in (registry or {}).get("lanzadores", []):
        if other != launcher and not other.endswith(".cmd") and os.path.isfile(other) and is_our_launcher(other):
            escribir_atomico(other, _render_launcher(home))
            os.chmod(other, 0o755)  # noqa: S103
    return launcher, [launcher]


def is_in_path(folder):
    target = os.path.normcase(os.path.realpath(folder))
    return any(os.path.normcase(os.path.realpath(p)) == target for p in os.environ.get("PATH", "").split(os.pathsep) if p)


def shell_profile_info(target_bin):
    user_home = os.path.expanduser("~")
    shell = os.path.basename(os.environ.get("SHELL", ""))
    display_path = "$HOME/.local/bin" if target_bin == os.path.join(user_home, ".local", "bin") else target_bin
    export_line = 'export PATH="{}:$PATH"'.format(display_path)
    if shell == "zsh":
        return os.path.join(os.environ.get("ZDOTDIR") or user_home, ".zshrc"), export_line
    if shell == "bash":
        return os.path.join(user_home, ".bash_profile" if sys.platform == "darwin" else ".bashrc"), export_line
    if shell == "fish":
        return os.path.join(user_home, ".config", "fish", "config.fish"), 'set -gx PATH "{}" $PATH'.format(display_path)
    return os.path.join(user_home, ".profile"), export_line


def add_to_profile(target_bin):
    profile, export_line = shell_profile_info(target_bin)
    current = ""
    if os.path.isfile(profile):
        with open(profile, encoding="utf-8", errors="replace") as stream:
            current = stream.read()
    if PROFILE_START not in current:
        os.makedirs(os.path.dirname(profile), exist_ok=True)
        with open(profile, "a", encoding="utf-8") as stream:
            stream.write(("" if not current or current.endswith("\n") else "\n") + "\n{}\n{}\n{}\n".format(PROFILE_START, export_line, PROFILE_END))
    return profile


def remove_from_profile(profile):
    if not profile or not os.path.isfile(profile):
        return False
    with open(profile, encoding="utf-8", errors="replace") as stream:
        lines = stream.read().split("\n")
    outside, inside = [], False
    for line in lines:
        if line.strip() == PROFILE_START:
            inside = True
        elif line.strip() == PROFILE_END and inside:
            inside = False
        elif not inside:
            outside.append(line)
    if len(outside) == len(lines):
        return False
    escribir_atomico(profile, "\n".join(outside).rstrip("\n") + "\n")
    return True


def _windows_path(folder, add):
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ | winreg.KEY_WRITE) as key:
        try:
            value, reg_type = winreg.QueryValueEx(key, "Path")
        except FileNotFoundError:
            value, reg_type = "", winreg.REG_EXPAND_SZ
        parts = [p for p in str(value).split(";") if p]
        matches = [p for p in parts if os.path.normcase(os.path.expandvars(p)).rstrip("\\") == os.path.normcase(folder).rstrip("\\")]
        if bool(matches) == add:
            return False
        updated = parts + [folder] if add else [p for p in parts if p not in matches]
        reg_type = reg_type if reg_type in (winreg.REG_SZ, winreg.REG_EXPAND_SZ) else winreg.REG_EXPAND_SZ
        winreg.SetValueEx(key, "Path", 0, reg_type, ";".join(updated))
    try:
        import ctypes
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "Environment", 0x2, 5000, ctypes.byref(ctypes.c_ulong()))
    except Exception:  # noqa: BLE001, S110
        pass
    return True


def ensure_path(home, registry):
    target_bin = bin_dir(home)
    if has_custom_home() and not is_in_path(target_bin):
        return "El comando quedó en {} (UXYNGRAPHAR_HOME propio): no toqué tu PATH. Añádelo tú si lo quieres en el PATH.".format(target_bin)
    if IS_WINDOWS:
        if _windows_path(target_bin, True):
            registry["path_windows"] = target_bin
            return "Añadí {} a tu PATH de usuario. Abre una terminal NUEVA para usar el comando uxyngraphar.".format(target_bin)
        return ""
    if is_in_path(target_bin):
        return ""
    profile = add_to_profile(target_bin)
    registry["perfil"] = profile
    return 'Añadí {} al PATH en {}. Abre una terminal nueva (o ejecuta: export PATH="{}:$PATH").'.format(target_bin, profile, target_bin)


NO_CHANGES = -1
INCOMPATIBLE_DATA = 3

# 1.x compatibility aliases
TRADUCCIONES_ARGPARSE, TRADUCCIONES_ARGPARSE_PLURAL = ARGPARSE_TRANSLATIONS, ARGPARSE_TRANSLATIONS_PLURAL
LANZADOR, SIN_CAMBIOS, DATOS_INCOMPATIBLES = LAUNCHER_TEMPLATE, NO_CHANGES, INCOMPATIBLE_DATA
traducir_argparse, es_nuestro, crear_lanzadores = localize_argparse, is_our_launcher, create_launchers
en_path, archivo_perfil, agregar_a_perfil, quitar_de_perfil = is_in_path, shell_profile_info, add_to_profile, remove_from_profile
_path_windows, asegurar_path = _windows_path, ensure_path

from .bootstrap_read import leer_registro, Candado, puede_abrir_panel, guardar_bienvenida, abrir_panel, escribir_registro, _volver, _probar_lanzador, activar_version, instalar, main  # noqa: E402, F401
from .bootstrap_download_read import escribir_atomico  # noqa: E402, F401

if __name__ == "__main__":
    sys.exit(main())
