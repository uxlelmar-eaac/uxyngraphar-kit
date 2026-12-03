# Segunda parte del instalador de una línea: lanzador «uxyngraphar», PATH, registro y main.
# Ver la cabecera de arranque_descarga.py (va delante en el archivo publicado y fija sus reglas).

import argparse
import json
import os
import subprocess
import sys
import time

# <solo-repositorio>  (publicar.py quita este bloque: en el archivo publicado arranque_descarga ya va delante)
from .bootstrap_download import *  # noqa: F401,F403
from .shortcuts import *  # noqa: F401,F403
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

def leer_registro(home):
    try:
        with open(os.path.join(home, "instalacion.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


class Candado(object):
    """Evita dos instalaciones a la vez en la misma carpeta (un candado de más de 15 minutos se considera abandonado)."""

    def __init__(self, home):
        self.ruta = os.path.join(home, ".instalando")

    def __enter__(self):
        for _ in range(2):
            try:
                os.close(os.open(self.ruta, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                return self
            except FileExistsError:
                if time.time() - os.path.getmtime(self.ruta) < 900:
                    raise ErrorInstalacion("Hay otra instalación de uxyngraphar en curso. Espera a que termine (o borra {} si no es así).".format(self.ruta)) from None
                os.remove(self.ruta)
        raise ErrorInstalacion("No pude crear {}.".format(self.ruta))

    def __exit__(self, *_):
        try:
            os.remove(self.ruta)
        except OSError:
            pass


def puede_abrir_panel():
    """Hay una persona delante de una terminal con escritorio: el instalador sigue en el navegador."""
    if any(str(os.environ.get(v, "")).strip().lower() not in ("", "0", "false") for v in ENTORNOS_SIN_PERSONA):
        return False
    try:
        if not sys.stdout.isatty():
            return False
    except (AttributeError, ValueError):
        return False
    return ES_WINDOWS or sys.platform == "darwin" or bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def guardar_bienvenida(home, datos):
    """Lo que pasó en esta instalación (para la pantalla de bienvenida del panel)."""
    datos = dict(datos, pasos=list(PASOS))
    escribir_atomico(os.path.join(home, "ultima-instalacion.json"), json.dumps(datos, indent=2, ensure_ascii=True) + "\n")


def abrir_panel(home):
    """Abre el panel en modo bienvenida con la versión recién activada. Si no puede, deja las instrucciones de la consola."""
    try:
        with open(os.path.join(home, "ultima-instalacion.json"), encoding="utf-8") as f:
            lanzador = json.load(f).get("lanzador", "")
    except (OSError, ValueError):
        lanzador = ""
    if not lanzador or not os.path.isfile(lanzador):
        return 0
    decir("\nAbriendo el panel de uxyngraphar en tu navegador para terminar la configuración...", "paso")
    try:
        return subprocess.call([sys.executable, lanzador, "panel", "--bienvenida"])
    except KeyboardInterrupt:
        return 0


def escribir_registro(home, registro):
    escribir_atomico(os.path.join(home, "instalacion.json"), json.dumps(registro, indent=2, ensure_ascii=True) + "\n")


def _volver(home, actual_previo, respaldo):
    lanzadores = leer_registro(home).get("lanzadores", [])
    if restaurar_casa(home, respaldo) and lanzadores:   # los comandos ya escritos siguen ahí: que la desinstalación los encuentre
        registro = leer_registro(home)
        registro["lanzadores"] = sorted(set(registro.get("lanzadores", []) + lanzadores))
        escribir_registro(home, registro)
    ruta = os.path.join(home, "actual")
    if actual_previo:
        escribir_atomico(ruta, actual_previo + "\n")
    elif os.path.exists(ruta):
        os.remove(ruta)


def _probar_lanzador(lanzador, version):
    r = subprocess.run([sys.executable, lanzador, "version"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       stdin=subprocess.DEVNULL, env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                       universal_newlines=True, encoding="utf-8", errors="replace")
    if r.returncode != 0 or "uxyngraphar " + version not in r.stdout:
        raise ErrorInstalacion("La versión {} quedó instalada pero el comando no responde:\n{}".format(version, r.stdout.strip()[-2000:]))


def activar_version(home, version, lanzador=""):
    """Activa una versión ya guardada y completa sin dejar nunca la herramienta rota: respalda los datos de la casa, los
    adapta con la propia versión, cambia «actual» y prueba el comando. Si algo falla, todo vuelve a como estaba.
    Devuelve el registro actualizado (anterior y última buena)."""
    carpeta = os.path.join(home, "versiones", version)
    if not version_completa(carpeta):
        raise ErrorInstalacion("La versión {} no está guardada completa en {}.".format(version, carpeta))
    actual_previo = version_activa(home)
    previo_valido = actual_previo if version_completa(os.path.join(home, "versiones", actual_previo or "-")) else ""
    respaldo = respaldar_casa(home)
    try:
        codigo, salida = ejecutar_motor(carpeta, home, "_casa", "migrar")
        if codigo != 0:
            if codigo == DATOS_INCOMPATIBLES:
                raise ErrorInstalacion("La versión {} no entiende los datos de esta instalación (son de una versión más nueva) "
                                       "y no hay un respaldo compatible:\n{}".format(version, salida.strip()[-2000:]))
            raise ErrorInstalacion("La versión {} no pudo preparar los datos de la instalación:\n{}".format(version, salida.strip()[-2000:]))
        escribir_atomico(os.path.join(home, "actual"), version + "\n")
        codigo, salida = ejecutar_motor(carpeta, home, "version")
        if codigo != 0 or "uxyngraphar " + version not in salida:
            raise ErrorInstalacion("La versión {} no responde tras activarla:\n{}".format(version, salida.strip()[-2000:]))
        if lanzador:
            _probar_lanzador(lanzador, version)
    except BaseException:
        _volver(home, actual_previo, respaldo)
        raise
    registro = leer_registro(home)
    if previo_valido and previo_valido != version:
        registro["anterior"] = previo_valido
    registro["ultima_buena"] = version
    escribir_registro(home, registro)
    return registro


def instalar(version, sin_path=False, con_panel=False, accesos=None, reparar=False):
    home = carpeta_home()
    decir("uxyngraphar {} -> {}".format(version, home), "titulo")
    os.makedirs(home, exist_ok=True)
    with Candado(home):
        apartadas = apartar_legado(home)
        anterior = version_activa(home)
        desde_legado = bool(anterior) and anterior in [os.path.basename(o) for o, _ in apartadas]
        try:
            limpiar_restos(home)
            nueva = instalar_version(home, version, forzar=reparar)
            if not nueva:
                decir("  La versión {} ya estaba descargada y verificada.".format(version), "ok")
            registro = leer_registro(home)
            lanzador, archivos = crear_lanzadores(home, registro)
            registro["lanzadores"] = sorted(set(registro.get("lanzadores", []) + archivos))
            registro["python"] = sys.executable
            escribir_registro(home, registro)
            registro = activar_version(home, version, lanzador)
        except BaseException:
            if version_activa(home) != version:
                devolver_legado(apartadas)
            raise
        decir("  Versión {} activa y comprobada.".format(version), "ok")
        path_pendiente = con_panel and not sin_path and not en_path(carpeta_bin(home))   # lo decide la persona en el panel
        aviso_path = "" if sin_path or path_pendiente else asegurar_path(home, registro)
        escribir_registro(home, registro)
        podar_versiones(home, [version, registro.get("anterior"), registro.get("ultima_buena")])
    comando = "uxyngraphar" if (ES_WINDOWS or aviso_path or en_path(os.path.dirname(lanzador))) else lanzador
    preguntados = False
    if accesos is not None or not anterior:   # se pregunta en la primera instalación; al actualizar, solo si se piden
        tipos = elegir_accesos(accesos)
        if tipos is not None:
            preguntados = True
            aplicar_accesos(home, lanzador, tipos, registro)
            escribir_atomico(os.path.join(home, "instalacion.json"), json.dumps(registro, indent=2, ensure_ascii=True) + "\n")
    guardar_bienvenida(home, {"version": version, "anterior": anterior, "lanzador": lanzador, "comando": comando,
                              "path_pendiente": path_pendiente, "sin_path": sin_path, "accesos_preguntados": preguntados,
                              "desde_legado": desde_legado})
    if reparar:
        decir("\nListo: uxyngraphar {} reparado (descargado de nuevo, comprobado y activo).".format(version), "ok")
        return SIN_CAMBIOS
    if anterior == version and not desde_legado:
        decir("\nYa tenías uxyngraphar {}: no hay nada que actualizar.".format(version), "ok")
        decir("El panel sigue disponible cuando lo necesites:  {}".format(comando))
        return SIN_CAMBIOS
    antes = "{} del legado".format(anterior) if desde_legado else anterior
    decir("\nListo: uxyngraphar {} {}.".format(version, "activo (antes {})".format(antes) if anterior else "instalado"), "ok")
    if aviso_path:
        decir(aviso_path, "aviso")
    if desde_legado:
        decir("Tus proyectos con la instalación del legado siguen como estaban. Migra cada uno desde el panel o con:  "
              "{} migrar --repo RUTA  (primero simula; --aplicar migra con respaldo).".format(comando))
        return 0
    if anterior:
        decir("Tus repos siguen como estaban. Para actualizar sus sistemas:  {} actualizar --repo RUTA  (o desde el panel).".format(comando))
        decir("Si algo no va bien:  {} reparar   o vuelve a la anterior con  {} usar {}".format(comando, comando, anterior))
        return 0
    decir("\nQué sigue: abre el panel con  {}  (es el único comando que necesitas).\nDesde ahí eliges sistemas de gobernanza y los instalas, actualizas o quitas en tus repos.".format(comando), "seccion")
    shell = "powershell" if ES_WINDOWS else os.path.basename(os.environ.get("SHELL", "bash")) or "bash"
    if shell in ("bash", "zsh", "fish", "powershell"):
        perfil = {"bash": "~/.bashrc", "zsh": "~/.zshrc", "fish": "~/.config/fish/config.fish", "powershell": "$PROFILE"}[shell]
        decir("Autocompletado de la terminal (opcional):  {} completado {} >> {}".format(comando, shell, perfil))
    return 0


def main(argv=None):
    preparar_consola()
    traducir_argparse()
    ap = argparse.ArgumentParser(prog="instalar-uxyngraphar", description="Instala o actualiza la herramienta uxyngraphar en este equipo.")
    ap.add_argument("--version", default="", help="versión concreta (X.Y.Z); por defecto la de este instalador")
    ap.add_argument("--sin-path", action="store_true", help="no tocar el PATH ni los archivos de inicio de la terminal")
    ap.add_argument("--consola", action="store_true", help="todo en la terminal: no abrir el panel del navegador al terminar")
    ap.add_argument("--sin-firma", action="store_true",
                    help="no comprobar la procedencia de la descarga con gh attestation verify (solo la huella SHA256)")
    ap.add_argument("--accesos", default=None, help="accesos directos sin preguntar, separados por comas: menu,escritorio,barra")
    ap.add_argument("--sin-accesos", action="store_true", help="no crear accesos directos ni preguntar por ellos")
    ap.add_argument("--reparar", action="store_true", help="vuelve a descargar y comprobar la versión aunque ya esté instalada "
                                                            "y rehace el comando (arregla una instalación dañada)")
    a = ap.parse_args(argv)
    OPCIONES["sin_firma"] = a.sin_firma
    accesos = None
    if a.sin_accesos or os.environ.get("UXYNGRAPHAR_SIN_ACCESOS"):
        accesos = []
    elif a.accesos is not None:
        accesos = [t.strip() for t in a.accesos.split(",") if t.strip()]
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
    con_panel = not a.consola and not os.environ.get("UXYNGRAPHAR_CONSOLA") and puede_abrir_panel()
    try:
        codigo = instalar(version, a.sin_path or bool(os.environ.get("UXYNGRAPHAR_SIN_PATH")), con_panel, accesos, a.reparar)
        if codigo == SIN_CAMBIOS:   # ya estaba esa versión: no hay nada que configurar en el panel
            return 0
        return abrir_panel(carpeta_home()) if codigo == 0 and con_panel else codigo
    except ErrorInstalacion as exc:
        fallo(str(exc))
        return 1
    except KeyboardInterrupt:
        fallo("Cancelado. No quedó nada a medias: la versión anterior (si había) sigue activa.")
        return 130

from .bootstrap_download import decir  # noqa: E402
from .bootstrap_download_read import escribir_atomico  # noqa: E402

