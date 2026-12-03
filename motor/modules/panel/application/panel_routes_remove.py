"""API del panel: una función por ruta, agrupadas por área (catálogo, proyecto, proyectos, flujos guardados,
herramienta). Cada función recibe los datos del pedido (query o JSON) y devuelve lo que va en «ok»."""

from __future__ import annotations

from . import panel_routes_helpers as _ayudas
globals().update({k: v for k, v in vars(_ayudas).items() if not k.startswith("__")})

import threading
import time
from pathlib import Path
from typing import Any

import casa
import catalogo
import flujos_guardados as guardados
import generador
import generar
import herramienta
import proyectos
import publicacion
import remoto
import repo

import transaccion

ERRORES_USUARIO = (ValueError, FileNotFoundError, FileExistsError, PermissionError,
                   remoto.SinServidor, remoto.NoEncontrado)   # remoto.SesionRechazada es un PermissionError
ERRORES_CONFLICTO = (transaccion.ProyectoOcupado,)
# Rutas POST que cambian algo y van al registro de auditoría (M-11): ruta → nombre de la acción.
AUDITADAS = {"/api/repo/instalar": "instalar", "/api/sistemas/traer": "traer del servidor", "/api/repo/actualizar": "actualizar", "/api/repo/quitar": "quitar",
             "/api/repo/desinstalar": "retirar", "/api/repo/flujo": "flujo",
             "/api/repo/flujo/presets/guardar": "guardar preset de flujo",
             "/api/repo/flujo/presets/activar": "activar preset de flujo",
             "/api/repo/flujo/presets/borrar": "borrar preset de flujo",
             "/api/repo/deshacer": "deshacer", "/api/repo/nomenclatura": "nomenclatura migrar",
             "/api/repo/integracion": "integración de verificar", "/api/grupos/actualizar": "actualizar grupo",
             "/api/repo/memorias/nueva": "nueva memoria", "/api/repo/memorias/aprobar": "aprobar memoria",
             "/api/repo/memorias/archivar": "archivar memoria",
             "/api/grupos/aplicar-flujo": "aplicar flujo al grupo",
             "/api/catalogo/instalar-en": "instalar", "/api/flujos/aplicar": "aplicar flujo",
             "/api/flujos/traer": "traer flujo del Mercado",
             "/api/herramienta/proyectos": "actualizar proyectos", "/api/herramienta/desinstalar": "desinstalar",
             "/api/herramienta/actualizar": "actualizar herramienta", "/api/herramienta/usar": "usar versión",
             "/api/herramienta/anterior": "volver a la versión anterior", "/api/herramienta/reparar": "reparar",
             "/api/cuenta/cerrar": "cerrar sesión", "/api/biblioteca/sincronizar": "sincronizar biblioteca",
             "/api/creador/bajar": "bajar borrador del Creador", "/api/creador/subir": "subir borrador al Creador",
             "/api/catalogo/publicar": "publicar sistema", "/api/agente/decidir": "decidir propuesta del agente",
             "/api/conexiones/conectar": "conectar agente",
             "/api/github/guardar": "configurar respaldo en GitHub", "/api/github/quitar": "quitar respaldo en GitHub",
             "/api/github/respaldar": "respaldar en GitHub", "/api/repo/git": "subir o no uxyngraphar a git", "/api/conexiones/desconectar": "desconectar agente",
             "/api/reportes/enviar": "reportar al autor",
             "/api/mis-sistemas/eliminar": "eliminar sistema (a la papelera)", "/api/mis-sistemas/restaurar": "restaurar de la papelera",
             "/api/mis-sistemas/vaciar": "vaciar papelera", "/api/mis-sistemas/duplicar": "duplicar sistema",
             "/api/mis-sistemas/renombrar": "cambiar el nombre de un sistema", "/api/proyectos/quitar": "quitar proyecto del panel",
             "/api/mis-sistemas/archivar": "archivar en el Taller", "/api/catalogo/archivo/borrar": "borrar archivo de un sistema",
             "/api/catalogo/archivo/renombrar": "renombrar archivo de un sistema",
             "/api/catalogo/importar": "importar sistema (zip, archivos o carpeta)"}

def _quitar_proyecto(ruta: str, d: dict | None = None) -> dict:
    """«Solo desvincular» por defecto; con {"todo": true} retira además lo de uxyngraphar (exige "confirmar")."""
    todo = bool(d and d.get("todo") is True)
    if todo and not d.get("confirmar"):   # type: ignore[union-attr]
        raise FaltaConfirmacion("quitar todo lo de uxyngraphar del proyecto: confirma con «confirmar»")
    return __import__("quitar_proyecto").quitar(ruta, todo)


def _carpeta(d: dict) -> dict:
    org = __import__("organizacion")
    accion = _campo(d, "accion", str)
    if accion == "crear":
        return org.crear_carpeta(_campo(d, "nombre", str), d.get("color"))
    if accion == "cambiar":
        return org.cambiar_carpeta(_campo(d, "id", str), d.get("nombre"), d.get("color"))
    if accion == "borrar":
        return org.borrar_carpeta(_campo(d, "id", str))
    raise ValueError(f"acción desconocida «{accion}»: crear, cambiar o borrar")


def _carpeta_sistemas(d: dict) -> dict:
    ms = __import__("mis_sistemas")
    accion = _campo(d, "accion", str)
    if accion == "crear":
        return ms.crear_carpeta(_campo(d, "nombre", str), d.get("padre") or None)
    if accion == "renombrar":
        return ms.renombrar_carpeta(_campo(d, "id", str), _campo(d, "nombre", str))
    if accion == "mover":
        return ms.mover_carpeta(_campo(d, "id", str), d.get("padre") or None, d.get("antes") or None)
    if accion == "borrar":
        dentro = ms.contenido_carpeta(_campo(d, "id", str))
        if (dentro["sistemas"] or dentro["carpetas"]) and d.get("confirmar") is not True:
            raise FaltaConfirmacion(f"la carpeta tiene {len(dentro['sistemas'])} sistema(s) y {dentro['carpetas']} subcarpeta(s); "
                                    "confírmalo: los sistemas pasan a la raíz y no se borra ninguno")
        return ms.borrar_carpeta(d["id"], confirmar=True)
    raise ValueError(f"acción desconocida «{accion}»: crear, renombrar, mover o borrar")


def _borrar_de_sistema(d: dict) -> dict:
    pid, rel = _campo(d, "id", str), _campo(d, "rel", str)
    if d.get("carpeta") is True:
        borrados = catalogo.borrar_carpeta_de_sistema(pid, rel)
    else:
        catalogo.borrar_archivo(pid, rel)
        borrados = [rel]
    return {"borrados": borrados, "errores": __import__("especificacion").validar_sistema(catalogo.carpeta(pid))}


def _vaciar_papelera(d: dict) -> int:
    if d.get("confirmar") is not True:
        raise FaltaConfirmacion("vaciar la papelera borra para siempre: confírmalo")
    return __import__("mis_sistemas").vaciar(d.get("entrada") or None)


def _etiqueta(d: dict) -> dict:
    org = __import__("organizacion")
    accion = _campo(d, "accion", str)
    if accion == "crear":
        return org.crear_etiqueta(_campo(d, "nombre", str), d.get("color"))
    if accion == "cambiar":
        return org.cambiar_etiqueta(_campo(d, "nombre", str), d.get("nuevo"), d.get("color"))
    if accion == "borrar":
        return org.borrar_etiqueta(_campo(d, "nombre", str))
    raise ValueError(f"acción desconocida «{accion}»: crear, cambiar o borrar")

