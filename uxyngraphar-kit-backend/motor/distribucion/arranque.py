# Segunda parte del instalador de una línea: lanzador «uxyngraphar», PATH, registro y main.
# Ver la cabecera de arranque_descarga.py (va delante en el archivo publicado y fija sus reglas).

import argparse
import json
import os
import subprocess
import sys
import time

# <solo-repositorio>  (publicar.py quita este bloque: en el archivo publicado arranque_descarga ya va delante)
from arranque_descarga import *  # noqa: F401,F403
from accesos import *  # noqa: F401,F403
from arranque_path import asegurar_path, crear_lanzadores, en_path, es_nuestro, agregar_a_perfil, quitar_de_perfil, archivo_perfil  # noqa: E402,F401
from arranque_activar import (  # noqa: E402,F401
    Candado, DATOS_INCOMPATIBLES, SIN_CAMBIOS, abrir_panel, activar_version, escribir_registro, guardar_bienvenida,
    instalar, leer_registro, puede_abrir_panel, _probar_lanzador, _volver,
)
# </solo-repositorio>

# Textos de argparse en español (uso, ayuda y errores): los usan el instalador y todos los comandos del kit.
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


INSTALLER_STRINGS = {}  # __INSTALLER_STRINGS__


def _installer_lang():
    raw = os.environ.get("UXYNGRAPHAR_LANG") or ""
    if not raw:
        raw = os.environ.get("LC_ALL") or os.environ.get("LANG") or ""
    code = raw.strip().lower().replace("_", "-").split(".", 1)[0].split("-", 1)[0]
    return code if code in ("es", "en") else "es"


def _tr(key, fallback):
    lang = _installer_lang()
    table = INSTALLER_STRINGS.get(lang) or {}
    return table.get(key) or (INSTALLER_STRINGS.get("es") or {}).get(key) or fallback


def traducir_argparse():
    """Localizes argparse texts according to UXYNGRAPHAR_LANG (ES by default, native EN when en)."""
    if os.environ.get("UXYNGRAPHAR_LANG", "").strip().lower().startswith("en"):
        return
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


def main(argv=None):
    preparar_consola()
    traducir_argparse()
    ap = argparse.ArgumentParser(
        prog="instalar-uxyngraphar",
        description=_tr("installer.desc", "Instala o actualiza la herramienta uxyngraphar en este equipo."),
    )
    ap.add_argument("--version", default="", help=_tr("installer.opt.version", "versión concreta (X.Y.Z); por defecto la de este instalador"))
    ap.add_argument("--no-path", "--sin-path", dest="sin_path", action="store_true", help=_tr("installer.opt.no_path", "no tocar el PATH ni los archivos de inicio de la terminal"))
    ap.add_argument("--console", "--consola", dest="consola", action="store_true", help=_tr("installer.opt.console", "todo en la terminal: no abrir el panel del navegador al terminar"))
    ap.add_argument("--no-signature", "--sin-firma", dest="sin_firma", action="store_true",
                    help=_tr("installer.opt.no_signature", "no comprobar la procedencia de la descarga con gh attestation verify (solo la huella SHA256)"))
    ap.add_argument("--shortcuts", "--accesos", dest="accesos", default=None, help=_tr("installer.opt.shortcuts", "accesos directos sin preguntar, separados por comas: menu,desktop,taskbar"))
    ap.add_argument("--no-shortcuts", "--sin-accesos", dest="sin_accesos", action="store_true", help=_tr("installer.opt.no_shortcuts", "no crear accesos directos ni preguntar por ellos"))
    ap.add_argument("--repair", "--reparar", dest="reparar", action="store_true", help=_tr("installer.opt.repair", "vuelve a descargar y comprobar la versión aunque ya esté instalada y rehace el comando"))
    a = ap.parse_args(argv)
    OPCIONES["sin_firma"] = a.sin_firma
    accesos = None
    _SHORTCUT_ALIASES = {"desktop": "escritorio", "taskbar": "barra"}
    if a.sin_accesos or os.environ.get("UXYNGRAPHAR_NO_SHORTCUTS") or os.environ.get("UXYNGRAPHAR_SIN_ACCESOS"):
        accesos = []
    elif a.accesos is not None:
        accesos = [_SHORTCUT_ALIASES.get(t.strip(), t.strip()) for t in a.accesos.split(",") if t.strip()]
        malos = [t for t in accesos if t not in ACCESO_TIPOS]
        if malos:
            fallo("Accesos no válidos: {}. Usa: {}.".format(", ".join(malos), ",".join(ACCESO_TIPOS)))
            return 2
    problema = problema_python()
    if problema:
        fallo(problema)
        return 1
    version = (a.version or VERSION).strip().lstrip("v")
    if version.startswith("__"):
        fallo("Esta copia del instalador es la del repositorio y no lleva versión fija: indica una con --version X.Y.Z.")
        return 2
    if not VERSION_RE.match(version):
        fallo("Versión no válida: «{}». Usa el formato X.Y.Z (por ejemplo --version 1.0.0).".format(version))
        return 2
    con_panel = not a.consola and not (os.environ.get("UXYNGRAPHAR_CONSOLE") or os.environ.get("UXYNGRAPHAR_CONSOLA")) and puede_abrir_panel()
    try:
        codigo = instalar(version, a.sin_path or bool(os.environ.get("UXYNGRAPHAR_NO_PATH") or os.environ.get("UXYNGRAPHAR_SIN_PATH")), con_panel, accesos, a.reparar)
        if codigo == SIN_CAMBIOS:   # ya estaba esa versión: no hay nada que configurar en el panel
            return 0
        return abrir_panel(carpeta_home()) if codigo == 0 and con_panel else codigo
    except ErrorInstalacion as exc:
        fallo(str(exc))
        return 1
    except KeyboardInterrupt:
        fallo("Cancelado. No quedó nada a medias: la versión anterior (si había) sigue activa.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
