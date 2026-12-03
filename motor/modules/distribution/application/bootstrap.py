import argparse
import json
import os
import subprocess
import sys
import time
from .bootstrap_download import *  # noqa: F401,F403
from .shortcuts import *  # noqa: F401,F403
TRADUCCIONES_ARGPARSE = {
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
TRADUCCIONES_ARGPARSE_PLURAL = {"expected %s argument": "necesita %s valor", "expected %s arguments": "necesita %s valores"}
def _traducir(texto):
    return TRADUCCIONES_ARGPARSE.get(texto, texto)
def _traducir_plural(uno, varios, n):
    texto = uno if n == 1 else varios
    return TRADUCCIONES_ARGPARSE_PLURAL.get(texto, texto)
def traducir_argparse():
    """Pone en español los textos de argparse (uso, ayuda y errores) en todo el proceso: argparse los pide a gettext en
    el momento de mostrarlos, así que basta con cambiar sus funciones de traducción."""
    argparse._ = _traducir
    argparse.ngettext = _traducir_plural
    # Python 3.10 y 3.11 escriben «argument --x: …» sin pasar por gettext.
    if not getattr(argparse.ArgumentError.__str__, "_uxyngraphar", False):
        original = argparse.ArgumentError.__str__

        def _str(self):
            texto = original(self)
            return texto[len("argument "):] if texto.startswith("argument ") and self.argument_name else texto

        _str._uxyngraphar = True
        argparse.ArgumentError.__str__ = _str
LANZADOR = '''#!__PYTHON__
# __MARCA__: lo creó el instalador de uxyngraphar. Se quita con «uxyngraphar desinstalar».
import json
import os
import runpy
import sys

HOME = __HOME__


def _leer(nombre):
    try:
        with open(os.path.join(HOME, nombre), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def _cli(version):
    """motor/uxyngraphar.py de una versión completa de esta línea, o cadena vacía."""
    if not version:
        return ""
    carpeta = os.path.join(HOME, "versiones", version)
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


def _casa_por_defecto():
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
        return os.path.join(base, "uxyngraphar")
    return os.path.join(os.path.expanduser("~"), ".uxyngraphar")


def main():
    activa = _leer("actual").strip()
    cli = _cli(activa)
    if not cli:   # plan B: la última versión buena, la anterior o la más reciente que esté completa
        try:
            registro = json.loads(_leer("instalacion.json") or "{}")
        except ValueError:
            registro = {}
        try:
            guardadas = sorted(os.listdir(os.path.join(HOME, "versiones")), key=_clave, reverse=True)
        except OSError:
            guardadas = []
        for v in [registro.get("ultima_buena"), registro.get("anterior")] + guardadas:
            cli = _cli(v)
            if cli:
                sys.stderr.write("Aviso: la versión activa de uxyngraphar ({}) no está completa; uso la {}. "
                                 "Ejecuta «uxyngraphar reparar» para dejarla bien.\\n".format(activa or "?", v))
                break
    if not cli:
        sys.stderr.write("uxyngraphar no está bien instalado en " + HOME + ". Vuelve a ejecutar el comando de instalación "
                         "de una línea: repara la herramienta sin tocar tus proyectos.\\n")
        return 1
    if os.path.normcase(os.path.abspath(HOME)) != os.path.normcase(os.path.abspath(_casa_por_defecto())):
        os.environ["UXYNGRAPHAR_HOME"] = HOME
    os.environ["UXYNGRAPHAR_LANZADOR"] = os.path.abspath(__file__)
    sys.argv[0] = cli
    runpy.run_path(cli, run_name="__main__")
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''
def _texto_lanzador(home):
    python = sys.executable if " " not in sys.executable else "/usr/bin/env python3"
    return LANZADOR.replace("__PYTHON__", python).replace("__MARCA__", MARCA).replace("__HOME__", repr(home))
def es_nuestro(ruta):
    try:
        with open(ruta, encoding="utf-8", errors="replace") as f:
            return MARCA in f.read(2000)
    except OSError:
        return False
def crear_lanzadores(home, registro=None):
    """Escribe el comando «uxyngraphar» y pone al día los demás lanzadores nuestros que ya conste haber creado.
    Devuelve (archivo .py del lanzador, lista de archivos creados)."""
    bin_dir = carpeta_bin(home)
    os.makedirs(bin_dir, exist_ok=True)
    if ES_WINDOWS:
        lanzador = os.path.join(bin_dir, "uxyngraphar-lanzador.py")
        escribir_atomico(lanzador, _texto_lanzador(home))
        cmd = os.path.join(bin_dir, "uxyngraphar.cmd")   # Windows solo reconoce como comando .exe/.cmd/.bat
        # Dos líneas: %ERRORLEVEL% se expande después de ejecutar Python, así el .cmd devuelve su código de salida.
        escribir_atomico(cmd, "@rem {} (generado; no se guarda en el repositorio)\r\n@\"{}\" \"{}\" %*\r\n@exit /b %ERRORLEVEL%\r\n".format(MARCA, sys.executable, lanzador))
        return lanzador, [lanzador, cmd]
    lanzador = os.path.join(bin_dir, "uxyngraphar")
    if os.path.exists(lanzador) and not es_nuestro(lanzador):
        lanzador = os.path.join(home, "bin", "uxyngraphar")
        decir("  Aviso: ya existe otro programa llamado uxyngraphar en {}; no lo toco. El comando queda en {}.".format(bin_dir, lanzador), "aviso")
        os.makedirs(os.path.dirname(lanzador), exist_ok=True)
    escribir_atomico(lanzador, _texto_lanzador(home))
    os.chmod(lanzador, 0o755)  # noqa: S103 - lanzador y accesos: ejecutables del usuario (0o755)
    for otro in (registro or {}).get("lanzadores", []):
        if otro != lanzador and not otro.endswith(".cmd") and os.path.isfile(otro) and es_nuestro(otro):
            escribir_atomico(otro, _texto_lanzador(home))
            os.chmod(otro, 0o755)  # noqa: S103 - lanzador y accesos: ejecutables del usuario (0o755)
    return lanzador, [lanzador]
def en_path(carpeta):
    objetivo = os.path.normcase(os.path.realpath(carpeta))
    return any(os.path.normcase(os.path.realpath(p)) == objetivo for p in os.environ.get("PATH", "").split(os.pathsep) if p)
def archivo_perfil(bin_dir):
    casa = os.path.expanduser("~")
    shell = os.path.basename(os.environ.get("SHELL", ""))
    ruta = "$HOME/.local/bin" if bin_dir == os.path.join(casa, ".local", "bin") else bin_dir
    linea = 'export PATH="{}:$PATH"'.format(ruta)
    if shell == "zsh":
        return os.path.join(os.environ.get("ZDOTDIR") or casa, ".zshrc"), linea
    if shell == "bash":
        return os.path.join(casa, ".bash_profile" if sys.platform == "darwin" else ".bashrc"), linea
    if shell == "fish":
        return os.path.join(casa, ".config", "fish", "config.fish"), "set -gx PATH \"{}\" $PATH".format(ruta)
    return os.path.join(casa, ".profile"), linea
def agregar_a_perfil(bin_dir):
    perfil, linea = archivo_perfil(bin_dir)
    actual = ""
    if os.path.isfile(perfil):
        with open(perfil, encoding="utf-8", errors="replace") as f:
            actual = f.read()
    if BLOQUE_INI not in actual:
        os.makedirs(os.path.dirname(perfil), exist_ok=True)
        with open(perfil, "a", encoding="utf-8") as f:
            f.write(("" if not actual or actual.endswith("\n") else "\n") + "\n{}\n{}\n{}\n".format(BLOQUE_INI, linea, BLOQUE_FIN))
    return perfil
def quitar_de_perfil(perfil):
    if not perfil or not os.path.isfile(perfil):
        return False
    with open(perfil, encoding="utf-8", errors="replace") as f:
        lineas = f.read().split("\n")
    fuera, dentro = [], False
    for linea in lineas:
        if linea.strip() == BLOQUE_INI:
            dentro = True
        elif linea.strip() == BLOQUE_FIN and dentro:
            dentro = False
        elif not dentro:
            fuera.append(linea)
    if len(fuera) == len(lineas):
        return False
    escribir_atomico(perfil, "\n".join(fuera).rstrip("\n") + "\n")
    return True
def _path_windows(carpeta, agregar):
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ | winreg.KEY_WRITE) as clave:
        try:
            valor, tipo = winreg.QueryValueEx(clave, "Path")
        except FileNotFoundError:
            valor, tipo = "", winreg.REG_EXPAND_SZ
        partes = [p for p in str(valor).split(";") if p]
        igual = [p for p in partes if os.path.normcase(os.path.expandvars(p)).rstrip("\\") == os.path.normcase(carpeta).rstrip("\\")]
        if bool(igual) == agregar:
            return False
        nuevas = partes + [carpeta] if agregar else [p for p in partes if p not in igual]
        tipo = tipo if tipo in (winreg.REG_SZ, winreg.REG_EXPAND_SZ) else winreg.REG_EXPAND_SZ
        winreg.SetValueEx(clave, "Path", 0, tipo, ";".join(nuevas))
    try:   # avisa a Windows para que las terminales nuevas vean el PATH actualizado
        import ctypes
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "Environment", 0x2, 5000, ctypes.byref(ctypes.c_ulong()))
    except Exception:  # noqa: BLE001, S110 - el aviso es cortesía; el PATH ya quedó guardado
        pass
    return True
def asegurar_path(home, registro):
    bin_dir = carpeta_bin(home)
    if home_propio() and not en_path(bin_dir):
        # Carpeta base propia: no toco el PATH ni los perfiles de la persona; solo digo dónde quedó.
        return "El comando quedó en {} (UXYNGRAPHAR_HOME propio): no toqué tu PATH. Añádelo tú si lo quieres en el PATH.".format(bin_dir)
    if ES_WINDOWS:
        if _path_windows(bin_dir, True):
            registro["path_windows"] = bin_dir
            return "Añadí {} a tu PATH de usuario. Abre una terminal NUEVA para usar el comando uxyngraphar.".format(bin_dir)
        return ""
    if en_path(bin_dir):
        return ""
    perfil = agregar_a_perfil(bin_dir)
    registro["perfil"] = perfil
    return "Añadí {} al PATH en {}. Abre una terminal nueva (o ejecuta: export PATH=\"{}:$PATH\").".format(bin_dir, perfil, bin_dir)
SIN_CAMBIOS = -1   # instalar(): la versión ya estaba activa; main() termina sin abrir el panel
DATOS_INCOMPATIBLES = 3   # código de «_casa migrar»: los datos de la casa son de una versión más nueva y no hay respaldo
if __name__ == "__main__":
    sys.exit(main())

from .bootstrap_read import leer_registro, Candado, puede_abrir_panel, guardar_bienvenida, abrir_panel, escribir_registro, _volver, _probar_lanzador, activar_version, instalar, main  # noqa: E402
from .bootstrap_download import decir  # noqa: E402
from .bootstrap_download_read import escribir_atomico  # noqa: E402

