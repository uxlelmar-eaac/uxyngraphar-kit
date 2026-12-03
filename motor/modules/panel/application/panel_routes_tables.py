"""Tablas GET/POST del panel."""
from __future__ import annotations

from pathlib import Path

import catalogo
import flujos_guardados as guardados
import generador
import herramienta
import proyectos
import publicacion
import remoto
import repo
import transaccion


def _conectar(d: dict) -> dict:
    """Sección Conectar: agentes, proyectos y prompt copy-paste."""
    import conexiones
    lista = proyectos.listar()
    agente = str(d.get("agente") or "cursor")
    proyecto = str(d.get("proyecto") or (lista[0] if lista else ""))
    texto = None
    if proyecto or agente:
        try:
            texto = conexiones.texto_conectar(agente, proyecto or "<ruta-del-proyecto>")
        except ValueError as e:
            texto = {"error": str(e), "prompt": "", "pasos": []}
    return {
        "agentes": conexiones.resumen(lista),
        "proyectos": [{"ruta": p, "nombre": Path(p).name} for p in lista],
        "texto": texto,
    }

from .panel_routes_helpers import (  # noqa: F401
    _bienvenida,
    _campo,
    _entero,
    _escribible,
    _estado_repo,
    _flujo_sin_escribir,
    _guardar_flujo,
    _presets_proyecto,
    _guardar_preset_proyecto,
    _activar_preset_proyecto,
    _borrar_preset_proyecto,
    _raiz,
    _retirar,
    _servidor,
    version,
)
from .panel_routes_account import (
    _agente_decidir,
    _agente_turno,
    _agregar,
    _biblioteca,
    _biblioteca_sincronizar,
    _borrador_web,
    _conflicto,
    _creador_chat,
    _creador_mejorar,
    _creador_revisar,
    _creador_sincronizar,
    _cuenta,
    _cuenta_consultar,
    _diagnostico,
    _flujos_mercado,
    _ia,
    _importar,
    _instalar_en,
    _integracion,
    _uxyn_retirado,
    _mejorar_fragmento,
    _registrados,
    _reporte,
    _sincronizar,
    sincronizar_en_fondo,
)
from .panel_routes_remove import (
    _borrar_de_sistema,
    _carpeta,
    _carpeta_sistemas,
    _etiqueta,
    _quitar_proyecto,
    _vaciar_papelera,
)


GET = {
    # cuenta (sesión del kit en este equipo)
    "/api/cuenta": _cuenta,
    "/api/biblioteca": _biblioteca,
    # servidor de sistemas de gobernanza
    "/api/sistemas/buscar": _servidor,
    # catálogo
    "/api/catalogo": lambda d: catalogo.listar(),
    "/api/catalogo/archivos": lambda d: catalogo.archivos(_campo(d, "id")),
    "/api/catalogo/reloj": lambda d: catalogo.reloj(_campo(d, "id")),
    "/api/anotaciones": lambda d: __import__("anotaciones").listar(_campo(d, "id", str)),
    "/api/catalogo/archivo": lambda d: catalogo.abrir_archivo(_campo(d, "id"), _campo(d, "rel")),
    # Lambdas: las funciones se definen más abajo; la referencia directa fallaría al importar.
    "/api/repo/sistema/archivos": lambda d: _sistema_instalado_archivos(d),  # noqa: PLW0108
    "/api/repo/sistema/archivo": lambda d: _sistema_instalado_abrir(d),  # noqa: PLW0108
    "/api/repo/sistema/reloj": lambda d: _sistema_instalado_reloj(d),  # noqa: PLW0108
    "/api/creador/borrador": lambda d: _borrador_web(_campo(d, "slug", str)),
    "/api/catalogo/completitud": lambda d: catalogo.completitud(_campo(d, "id")),
    "/api/catalogo/pendientes": lambda d: generador.pendientes(_campo(d, "id")),
    "/api/catalogo/plantilla-spec": lambda d: generador.plantilla_spec(d.get("id") or "contratos-de-pago", d.get("familia") or "proceso"),
    # Creador local
    "/api/creador/modelos": lambda d: __import__("ia_local").modelos(),
    "/api/ia/suscripciones": lambda d: __import__("ia_local").suscripciones(),
    "/api/ia/suscripciones/estado": lambda d: __import__("ia_local").estado_sesion_cli(_campo(d, "id", str)),
    "/api/creador/borradores": lambda d: __import__("creador").borradores(),
    "/api/agente/info": _uxyn_retirado,
    "/api/github": lambda d: __import__("respaldo_github").configuracion(),
    "/api/repo/git": lambda d: __import__("git_ignorar").estado(_raiz(d)),
    "/api/conexiones": lambda d: {"agentes": __import__("conexiones").resumen(proyectos.listar()),
                                  "mcp_manual": __import__("conexiones").mcp_manual()},
    "/api/mcp": lambda d: __import__("mcp_servidor").resumen_panel(proyectos.listar()),
    "/api/conectar": _conectar,
    "/api/agente/propuestas": _uxyn_retirado,
    "/api/agente/progreso": _uxyn_retirado,
    "/api/agente/conversaciones": _uxyn_retirado,
    "/api/agente/conversacion": _uxyn_retirado,
    # un proyecto
    "/api/repo/estado": _estado_repo,
    "/api/repo/flujo": lambda d: _flujo_sin_escribir(_raiz(d)),
    "/api/repo/flujo/presets": _presets_proyecto,
    "/api/repo/respaldos": lambda d: transaccion.listar(_raiz(d)),
    "/api/repo/integracion": lambda d: __import__("integracion").estado(_raiz(d)),
    "/api/repo/memorias": lambda d: __import__("memorias_repo").listar(_raiz(d)),
    # proyectos registrados
    "/api/proyectos": lambda d: proyectos.resumenes(),
    "/api/proyectos/carpetas": lambda d: proyectos.carpetas(d.get("ruta") or None),
    "/api/proyectos/buscar": lambda d: proyectos.buscar(_campo(d, "ruta")),
    # flujos guardados
    "/api/flujos": lambda d: guardados.listar(),
    "/api/flujos/exportar": lambda d: guardados.exportar(_campo(d, "id")),
    "/api/flujos/mercado": lambda d: _flujos_mercado(),
    # herramienta
    "/api/herramienta": lambda d: herramienta.info(),
    "/api/herramienta/ultima": lambda d: herramienta.ultima(bool(d.get("forzar"))),
    "/api/herramienta/progreso": lambda d: herramienta.progreso(),
    "/api/accesos": lambda d: herramienta.accesos(),
    "/api/bienvenida": _bienvenida,
    "/api/avisos": lambda d: __import__("diagnostico").avisos(),
    "/api/diagnostico": lambda d: _diagnostico(d),  # noqa: PLW0108 - _diagnostico se define más abajo
    "/api/grupos": lambda d: __import__("grupos").listar(),
    "/api/organizacion": lambda d: __import__("organizacion").leer(),
    "/api/mis-sistemas": lambda d: __import__("mis_sistemas").vista(),
    "/api/mis-sistemas/papelera": lambda d: __import__("mis_sistemas").papelera(),
    "/api/proyectos/plan-quitar": lambda d: __import__("quitar_proyecto").plan(_campo(d, "ruta", str)),
    "/api/mis-sistemas/archivados": lambda d: __import__("mis_sistemas").archivados(),
    "/api/mis-sistemas/avisos": lambda d: __import__("mis_sistemas").avisos_eliminar(_campo(d, "id", str)),
    "/api/grupos/matriz": lambda d: __import__("grupos").matriz(_campo(d, "nombre", str)),
    "/api/historial": lambda d: __import__("auditoria").leer(_entero(d, "limite", 100)),
    "/api/registros": lambda d: __import__("registros_panel").listar(_entero(d, "desde", 0)),
}
POST = {
    "/api/cuenta/iniciar": lambda d: remoto.pedir_codigo(str(d.get("equipo") or "") or None),
    "/api/cuenta/consultar": _cuenta_consultar,
    "/api/cuenta/cerrar": lambda d: remoto.cerrar_sesion(),
    "/api/biblioteca/sincronizar": _biblioteca_sincronizar,
    "/api/creador/bajar": lambda d: _creador_sincronizar("bajar", d),
    "/api/creador/subir": lambda d: _creador_sincronizar("subir", d),
    "/api/creador/mejorar": _creador_mejorar,
    "/api/creador/mejorar-fragmento": lambda d: _mejorar_fragmento(d),  # noqa: PLW0108 - se define más abajo
    "/api/anotaciones/crear": lambda d: __import__("anotaciones").crear(
        _campo(d, "id", str), _campo(d, "archivo", str), _campo(d, "tipo", str), _campo(d, "cita", str),
        _campo(d, "inicio", int), _campo(d, "fin", int), str(d.get("nota") or "")),
    "/api/anotaciones/cambiar": lambda d: __import__("anotaciones").cambiar(
        _campo(d, "id", str), _campo(d, "anotacion", str),
        estado=d.get("estado") if isinstance(d.get("estado"), str) else None,
        nota=d.get("nota") if isinstance(d.get("nota"), str) else None),
    "/api/anotaciones/borrar": lambda d: __import__("anotaciones").borrar(_campo(d, "id", str), _campo(d, "anotacion", str)),
    "/api/creador/revisar": _creador_revisar,
    "/api/creador/chat": _creador_chat,
    "/api/agente/turno": _agente_turno,
    "/api/github/guardar": lambda d: __import__("respaldo_github").guardar(
        str(d.get("destino") or "general"), _campo(d, "repo", str), str(d.get("token") or "") or None,
        str(d.get("frecuencia") or "cambio"), str(d.get("rama") or "")),
    "/api/github/quitar": lambda d: __import__("respaldo_github").quitar(str(d.get("destino") or "general")),
    "/api/github/probar": lambda d: __import__("respaldo_github").probar(
        str(d.get("destino") or "general"), str(d.get("repo") or "") or None, str(d.get("token") or "") or None),
    "/api/github/respaldar": lambda d: __import__("respaldo_github").respaldar(str(d.get("destino") or "general"), "manual"),
    "/api/repo/git": lambda d: __import__("git_ignorar").cambiar(_escribible(d), bool(_campo(d, "ignorar", bool)),
                                                                 bool(d.get("dejar_de_seguir"))),
    "/api/conexiones/conectar": lambda d: __import__("conexiones").conectar(_campo(d, "agente", str), list(_campo(d, "proyectos", list))),
    "/api/conexiones/desconectar": lambda d: __import__("conexiones").desconectar(_campo(d, "agente", str), list(_campo(d, "proyectos", list))),
    "/api/ia/suscripciones/iniciar": lambda d: __import__("ia_local").iniciar_sesion_cli(
        _campo(d, "proveedor", str), abrir_navegador=d.get("abrir_navegador", True) is not False),
    "/api/ia/suscripciones/cancelar": lambda d: __import__("ia_local").cancelar_sesion_cli(_campo(d, "id", str)),
    "/api/agente/decidir": _agente_decidir,
    "/api/agente/corregir": _uxyn_retirado,
    "/api/reportes/vista-previa": lambda d: _reporte(d, enviar=False),
    "/api/reportes/enviar": lambda d: _reporte(d, enviar=True),
    "/api/sistemas/traer": lambda d: {"ruta": str(remoto.traer(_campo(d, "ref", str)))},
    # catálogo y Creador de sistemas
    "/api/catalogo/crear": lambda d: str(catalogo.crear(_campo(d, "id"), _campo(d, "titulo"), d.get("descripcion", ""), familia=d.get("familia", "proceso"),
                                                        piezas=d.get("piezas"))),
    "/api/catalogo/importar": lambda d: _importar(d),  # noqa: PLW0108 - se define más abajo
    "/api/catalogo/generar": lambda d: generador.desde_spec(_campo(d, "spec"), aplicar=bool(d.get("aplicar"))),
    "/api/catalogo/pieza": lambda d: (catalogo.agregar_pieza if _campo(d, "accion") == "agregar" else catalogo.quitar_pieza)(_campo(d, "id"), _campo(d, "pieza")),
    "/api/catalogo/archivo": lambda d: {"errores": catalogo.guardar_archivo(_campo(d, "id"), _campo(d, "rel"), _campo(d, "contenido"))},
    "/api/catalogo/archivo/borrar": lambda d: _borrar_de_sistema(d),  # noqa: PLW0108 - se define más abajo
    "/api/catalogo/archivo/renombrar": lambda d: {"rutas": catalogo.renombrar_archivo(_campo(d, "id", str), _campo(d, "de", str), _campo(d, "a", str)),
                                                 "errores": __import__("especificacion").validar_sistema(catalogo.carpeta(d["id"]))},
    "/api/catalogo/version": lambda d: catalogo.versionar(_campo(d, "id"), _campo(d, "nivel"), nota=str(d.get("nota") or "")),
    "/api/catalogo/instalar-en": lambda d: [_instalar_en(r, list(_campo(d, "ids", list))) for r in _campo(d, "repos", list)],
    "/api/catalogo/publicar": lambda d: publicacion.publicar_local(
        _campo(d, "id", str), simular=bool(d.get("simular")), alinear_editor=bool(d.get("alinear_editor"))),
    # un proyecto
    "/api/repo/instalar": lambda d: repo.instalar(_escribible(d), list(_campo(d, "ids", list)), sistema_base=d.get("base") or None),
    "/api/repo/actualizar": lambda d: repo.actualizar(_escribible(d), list(d.get("ids") or []) or None, forzar=bool(d.get("forzar"))),
    "/api/repo/quitar": lambda d: repo.quitar(_escribible(d, "quitar con su trabajo", bool(d.get("con_trabajo"))), _campo(d, "id", str),
                                              bool(d.get("con_trabajo"))),
    "/api/repo/desinstalar": lambda d: _retirar(_escribible(d, "retirar con el trabajo", bool(d.get("con_trabajo"))),
                                                bool(d.get("con_trabajo"))),
    "/api/repo/verificar": lambda d: repo.verificar(_escribible(d)),
    "/api/repo/flujo": _guardar_flujo,
    "/api/repo/flujo/presets/guardar": _guardar_preset_proyecto,
    "/api/repo/flujo/presets/activar": _activar_preset_proyecto,
    "/api/repo/flujo/presets/borrar": _borrar_preset_proyecto,
    "/api/repo/nomenclatura": lambda d: __import__("vocabulario").aplicar(_escribible(d, "migrar el vocabulario", destructiva=True)),
    "/api/repo/integracion": lambda d: _integracion(d),  # noqa: PLW0108 - _integracion se define más abajo
    "/api/repo/memorias/nueva": lambda d: {"id": __import__("memorias_repo").crear(
        _escribible(d), _campo(d, "sistema", str), _campo(d, "slug", str), _campo(d, "titulo", str), str(d.get("texto") or ""),
        str(d.get("motivo") or ""), str(d.get("fuente") or ""), d.get("valida_hasta") or None)},
    "/api/repo/memorias/aprobar": lambda d: {"id": __import__("memorias_repo").aprobar(_escribible(d), _campo(d, "sistema", str), _campo(d, "id", str))},
    "/api/repo/memorias/archivar": lambda d: {"id": __import__("memorias_repo").archivar(_escribible(d), _campo(d, "sistema", str), _campo(d, "id", str))},
    "/api/grupos/guardar": lambda d: __import__("grupos").guardar(_campo(d, "nombre", str), _campo(d, "rutas", list)),
    "/api/grupos/borrar": lambda d: __import__("grupos").borrar(_campo(d, "nombre", str)),
    "/api/grupos/actualizar": lambda d: __import__("grupos").actualizar(_campo(d, "nombre", str)),
    "/api/grupos/verificar": lambda d: __import__("grupos").verificar(_campo(d, "nombre", str)),
    "/api/grupos/aplicar-flujo": lambda d: __import__("grupos").aplicar_flujo(_campo(d, "nombre", str), _campo(d, "id", str)),
    "/api/repo/deshacer": lambda d: transaccion.deshacer(_escribible(d, "deshacer", destructiva=True), d.get("respaldo") or None),
    # proyectos registrados
    "/api/proyectos/agregar": lambda d: _agregar(d),  # noqa: PLW0108 - _agregar se define más abajo
    "/api/proyectos/quitar": lambda d: _quitar_proyecto(_campo(d, "ruta"), d),
    # organización de «Mis proyectos»: carpetas, etiquetas y orden (solo la lista del panel)
    "/api/organizacion/carpeta": lambda d: _carpeta(d),  # noqa: PLW0108 - _carpeta se define más abajo
    "/api/organizacion/carpetas/ordenar": lambda d: __import__("organizacion").ordenar_carpetas(list(_campo(d, "ids", list))),
    "/api/organizacion/mover": lambda d: __import__("organizacion").mover(list(_campo(d, "rutas", list)), d.get("carpeta") or None,
                                                                         d.get("antes") or None),
    "/api/organizacion/etiqueta": lambda d: _etiqueta(d),  # noqa: PLW0108 - _etiqueta se define más abajo
    "/api/organizacion/etiquetar": lambda d: __import__("organizacion").etiquetar(list(_campo(d, "rutas", list)), _campo(d, "etiqueta", str),
                                                                                 d.get("poner", True) is not False),
    "/api/organizacion/etiquetas": lambda d: __import__("organizacion").poner_etiquetas(_campo(d, "ruta", str), list(_campo(d, "etiquetas", list))),
    # «Mis sistemas»: carpetas y orden del catálogo local (solo vista) y papelera, duplicar y cambiar el nombre
    "/api/mis-sistemas/carpeta": lambda d: _carpeta_sistemas(d),  # noqa: PLW0108 - se define más abajo
    "/api/mis-sistemas/mover": lambda d: __import__("mis_sistemas").mover(list(_campo(d, "ids", list)), d.get("carpeta") or None,
                                                                         d.get("antes") or None),
    "/api/mis-sistemas/archivar": lambda d: {"archivados": __import__("mis_sistemas").archivar(list(_campo(d, "ids", list)),
                                                                                               d.get("archivar", True) is not False)},
    "/api/mis-sistemas/eliminar": lambda d: __import__("mis_sistemas").eliminar(list(_campo(d, "ids", list))),
    "/api/mis-sistemas/restaurar": lambda d: __import__("mis_sistemas").restaurar(_campo(d, "entrada", str)),
    "/api/mis-sistemas/vaciar": lambda d: {"borradas": _vaciar_papelera(d)},
    "/api/mis-sistemas/duplicar": lambda d: __import__("mis_sistemas").duplicar(_campo(d, "id", str), _campo(d, "nuevo_id", str),
                                                                               _campo(d, "titulo", str)),
    "/api/mis-sistemas/renombrar": lambda d: __import__("mis_sistemas").renombrar(_campo(d, "id", str), _campo(d, "titulo", str),
                                                                                 d.get("nuevo_id") or None),
    # flujos guardados
    "/api/flujos/guardar": lambda d: guardados.guardar(_campo(d, "flujo")),
    "/api/flujos/desde-proyecto": lambda d: guardados.desde_proyecto(_raiz(d), _campo(d, "nombre", str), d.get("descripcion", "")),
    "/api/flujos/traer": lambda d: {"id": guardados.traer(_campo(d, "ref", str))},
    "/api/flujos/aplicar": lambda d: guardados.aplicar(_campo(d, "id", str), _registrados(_campo(d, "repos", list))),
    "/api/flujos/duplicar": lambda d: guardados.duplicar(_campo(d, "id")),
    "/api/flujos/borrar": lambda d: guardados.borrar(_campo(d, "id")),
    "/api/flujos/importar": lambda d: guardados.importar(_campo(d, "datos")),
    # herramienta
    "/api/herramienta/actualizar": lambda d: herramienta.actualizar(str(d.get("version") or "")),
    "/api/herramienta/usar": lambda d: herramienta.usar(_campo(d, "version")),
    "/api/herramienta/proyectos": lambda d: herramienta.actualizar_proyectos(),
    "/api/herramienta/anterior": lambda d: herramienta.volver_anterior(),
    "/api/herramienta/reparar": lambda d: herramienta.reparar(bool(d.get("proyectos"))),
    "/api/herramienta/desinstalar": lambda d: herramienta.desinstalar(str(d.get("alcance") or "herramienta"),
                                                                      list(d.get("rutas") or []), bool(d.get("con_trabajo")),
                                                                      bool(d.get("simular")), bool(d.get("con_catalogo"))),
    "/api/herramienta/path": lambda d: herramienta.agregar_path(),
    "/api/accesos": lambda d: herramienta.cambiar_accesos(list(d.get("tipos") or [])),
}

import api_aliases as _api_aliases  # noqa: E402
for _en_path, _es_path in _api_aliases.EN_TO_ES.items():
    if _es_path in GET:
        GET.setdefault(_en_path, GET[_es_path])
    if _es_path in POST:
        POST.setdefault(_en_path, POST[_es_path])


def _carpeta_sistema_instalado(d: dict):
    """Carpeta de un sistema ya instalado en el proyecto (solo lectura en el panel de Agentes)."""
    import especificacion as esp
    raiz = _raiz(d)
    pid = _campo(d, "id", str)
    c = raiz / esp.base.CARPETA_SISTEMAS_DE_GOBERNANZA / pid
    if not c.is_dir() or not esp.base.tiene_manifiesto(c):
        raise FileNotFoundError(f"«{pid}» no está instalado en {raiz}")
    return c


def _sistema_instalado_archivos(d: dict) -> list[str]:
    import especificacion as esp
    return esp.base.archivos_del_sistema(_carpeta_sistema_instalado(d))


def _sistema_instalado_abrir(d: dict) -> dict:
    return catalogo.abrir_en(_carpeta_sistema_instalado(d), _campo(d, "rel"))


def _sistema_instalado_reloj(d: dict) -> dict:
    return catalogo.reloj_en(_carpeta_sistema_instalado(d))
