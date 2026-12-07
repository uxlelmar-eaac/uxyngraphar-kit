# Activación e instalación (hermano de arranque.py).

import json
import os
import subprocess
import sys
import time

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


SIN_CAMBIOS = -1   # instalar(): la versión ya estaba activa; main() termina sin abrir el panel
DATOS_INCOMPATIBLES = 3   # código de «_casa migrar»: los datos de la casa son de una versión más nueva y no hay respaldo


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



# <solo-repositorio>
from arranque_descarga import (  # noqa: E402
    ErrorInstalacion, PASOS, ES_WINDOWS, VERSION, VERSION_RE, OPCIONES,
    carpeta_home, carpeta_bin, decir, fallo,
    version_activa, instalar_version, apartar_legado, devolver_legado, limpiar_restos,
    podar_versiones, respaldar_casa, restaurar_casa, ejecutar_motor, version_completa,
)
from arranque_path import crear_lanzadores, asegurar_path, en_path
from arranque_descarga_versiones import escribir_atomico
from accesos import ACCESO_TIPOS, ENTORNOS_SIN_PERSONA, aplicar_accesos, elegir_accesos
# </solo-repositorio>
