"""ArgumentParser builder for the uxyngraphar CLI."""
from __future__ import annotations

import argparse

import catalogo as catalog  # noqa: E402
import especificacion as spec  # noqa: E402
import nomenclatura as naming  # noqa: E402
import repo  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    import i18n

    i18n.apply_argparse()
    parser = argparse.ArgumentParser(
        prog="uxyngraphar",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(
        dest="cmd",
        required=True,
        metavar=i18n.t("cli.commands.metavar", domain="cli"),
        title=i18n.t("cli.commands.title", domain="cli"),
    )
    sub.add_parser("catalogo")
    sub.add_parser("sincronizar-comun")
    create_cmd = sub.add_parser("crear")
    create_cmd.add_argument("id")
    create_cmd.add_argument("--titulo", required=True)
    create_cmd.add_argument("--descripcion", default="")
    create_cmd.add_argument("--familia", required=True, choices=naming.NORMA["familias"])
    create_cmd.add_argument(
        "--piezas",
        help=f"piezas est\u00e1ndar separadas por comas (por defecto: {','.join(catalog.PIEZAS_AL_CREAR)})",
    )
    create_cmd.add_argument("--json", action="store_true", help="ruta y pendientes en JSON")
    imp_cmd = sub.add_parser(
        "importar",
        help="sistema nuevo con el esqueleto completo a partir de un zip, archivos o una carpeta, sin perder nada",
    )
    imp_cmd.add_argument("origen", nargs="+", help="un .zip, una carpeta o uno o varios archivos")
    imp_cmd.add_argument("--id", default="")
    imp_cmd.add_argument("--titulo", default="")
    imp_cmd.add_argument("--familia", default="", choices=["", *naming.NORMA["familias"]])
    imp_cmd.add_argument(
        "--modo",
        default="auto",
        choices=("auto", "crear", "adaptar"),
        help="crear: sistema nuevo a partir de los archivos; adaptar: ya es un sistema, solo se a\u00f1ade o adapta el n\u00facleo; auto: lo detecta",
    )
    imp_cmd.add_argument("--comprobar", action="store_true", help="solo muestra el resumen; no crea nada")
    imp_cmd.add_argument("--json", action="store_true")
    gen_cmd = sub.add_parser("generar")
    gen_sub = gen_cmd.add_subparsers(dest="accion", required=True)
    gen_tpl = gen_sub.add_parser("plantilla")
    gen_tpl.add_argument("--id", default="contratos-de-pago")
    gen_tpl.add_argument("--familia", default="proceso", choices=naming.NORMA["familias"])
    gen_from = gen_sub.add_parser("desde")
    gen_from.add_argument("spec", help="archivo JSON de especificaci\u00f3n, o \u00ab-\u00bb para leerla de la entrada est\u00e1ndar")
    gen_from.add_argument("--aplicar", action="store_true")
    gen_from.add_argument("--json", action="store_true")
    gen_pending = gen_sub.add_parser("pendientes")
    gen_pending.add_argument("id")
    gen_pending.add_argument("--json", action="store_true")
    nom_cmd = sub.add_parser("nomenclatura")
    nom_cmd.add_argument("accion", nargs="?", choices=("migrar",))
    nom_cmd.add_argument("--repo", default=".")
    nom_cmd.add_argument("--aplicar", action="store_true")
    val_cmd = sub.add_parser("validar")
    val_cmd.add_argument("ids", nargs="*")
    val_cmd.add_argument("--completitud", action="store_true")
    val_cmd.add_argument("--implementado", action="store_true", help="adem\u00e1s del formato, exige el contenido de un sistema implementado (no un esqueleto)")
    val_cmd.add_argument("--json", action="store_true")
    piece_cmd = sub.add_parser("pieza")
    piece_cmd.add_argument("id")
    piece_cmd.add_argument("accion", choices=("agregar", "quitar"))
    piece_cmd.add_argument("pieza", choices=list(spec.base.PIEZAS))
    ext_cmd = sub.add_parser("extension")
    ext_cmd.add_argument("id")
    ext_cmd.add_argument("accion", choices=("declarar",))
    ext_cmd.add_argument("carpeta")
    ext_cmd.add_argument("frase")
    ext_cmd.add_argument("--json", action="store_true")
    idx_cmd = sub.add_parser("indice-sistema")
    idx_cmd.add_argument("ids", nargs="*")
    ver_cmd = sub.add_parser(
        "version",
        description="Sube la versi\u00f3n de un sistema del cat\u00e1logo y a\u00f1ade su entrada al CHANGELOG.md. "
                    "(Sin argumentos, \u00abuxyngraphar version\u00bb dice la versi\u00f3n de la herramienta.)",
    )
    ver_cmd.add_argument("id")
    ver_cmd.add_argument("nivel", choices=catalog.NIVELES)
    ver_cmd.add_argument("--nota", default="", help="qu\u00e9 cambi\u00f3 (la l\u00ednea del CHANGELOG.md; si no, queda una para completar)")
    sub.add_parser("mis-sistemas").add_argument("--json", action="store_true")
    del_cmd = sub.add_parser("eliminar")
    del_cmd.add_argument("ids", nargs="+")
    del_cmd.add_argument("--si", action="store_true", help="no preguntar (aunque est\u00e9 instalado en proyectos)")
    trash_cmd = sub.add_parser("papelera")
    trash_cmd.add_argument("accion", nargs="?", choices=("ver", "vaciar"), default="ver")
    trash_cmd.add_argument("entrada", nargs="?", help="con \u00abvaciar\u00bb: solo esa entrada (por defecto, toda la papelera)")
    trash_cmd.add_argument("--si", action="store_true", help="confirma que \u00abvaciar\u00bb borra para siempre")
    trash_cmd.add_argument("--json", action="store_true")
    sub.add_parser("restaurar").add_argument("entrada", help="nombre de la entrada (uxyngraphar papelera) o id del sistema")
    dup_cmd = sub.add_parser("duplicar")
    dup_cmd.add_argument("id")
    dup_cmd.add_argument("nuevo_id", metavar="nuevo-id")
    dup_cmd.add_argument("--titulo", required=True)
    ren_cmd = sub.add_parser("renombrar")
    ren_cmd.add_argument("id")
    ren_cmd.add_argument("nuevo_id", metavar="nuevo-id", nargs="?")
    ren_cmd.add_argument("--titulo", required=True)
    sub.add_parser("archivar").add_argument("ids", nargs="+")
    sub.add_parser("desarchivar").add_argument("ids", nargs="+")
    build_cmd = sub.add_parser("construir")
    build_cmd.add_argument("ids", nargs="*")
    build_cmd.add_argument("--todos", action="store_true")
    build_cmd.add_argument("--destino", required=True)
    pkg_cmd = sub.add_parser("empaquetar")
    pkg_cmd.add_argument("ids", nargs="*")
    pkg_cmd.add_argument("--todos", action="store_true")
    pkg_cmd.add_argument("--destino", required=True)
    search_cmd = sub.add_parser("buscar")
    search_cmd.add_argument("texto", nargs="*")
    search_cmd.add_argument("--familia", default="", choices=naming.NORMA["familias"])
    search_cmd.add_argument("--json", action="store_true")
    info_cmd = sub.add_parser("info")
    info_cmd.add_argument("ref")
    info_cmd.add_argument("--json", action="store_true")
    fetch_cmd = sub.add_parser("traer")
    fetch_cmd.add_argument("refs", nargs="+")
    pub_cmd = sub.add_parser("publicar")
    pub_cmd.add_argument("ids", nargs="*")
    pub_cmd.add_argument("--todos", action="store_true")
    pub_cmd.add_argument("--simular", action="store_true")
    sess_cmd = sub.add_parser("sesion")
    sess_cmd.add_argument("accion", nargs="?", default="ver", choices=("guardar", "borrar", "ver"))
    sess_cmd.add_argument("token", nargs="?")
    sess_cmd.add_argument("--json", action="store_true")
    login_cmd = sub.add_parser("iniciar-sesion")
    login_cmd.add_argument("--equipo", help="nombre con el que ver\u00e1s este equipo en \u00abEquipos conectados\u00bb")
    login_cmd.add_argument("--no-abrir", action="store_true", help="no abrir el navegador (muestra el enlace)")
    sub.add_parser("cerrar-sesion")
    sync_cmd = sub.add_parser("sincronizar")
    sync_cmd.add_argument("--json", action="store_true")
    cache_cmd = sub.add_parser("cache")
    cache_cmd.add_argument("accion", nargs="?", choices=("limpiar",))
    rep_cmd = sub.add_parser("reportar")
    rep_cmd.add_argument("ref", help="sistema: id, editor/id o editor/id@versi\u00f3n")
    rep_cmd.add_argument("--tipo", choices=("problema", "mejora", "duda"))
    rep_cmd.add_argument("--texto", help="qu\u00e9 pas\u00f3 o qu\u00e9 falta (\u00ab-\u00bb lo lee de la entrada est\u00e1ndar)")
    rep_cmd.add_argument("--mejora", metavar="PMS-\u2026", help="env\u00eda una propuesta de mejora escrita por el agente en .uxyngraphar/trabajo/<id>/propuestas-de-mejora/ (implica --tipo mejora)")
    rep_cmd.add_argument("--repo", help="proyecto donde lo usas (para indicar la versi\u00f3n instalada)")
    rep_cmd.add_argument("--si", action="store_true", help="enviar sin preguntar (tras mostrar la vista previa)")
    rep_cmd.add_argument("--simular", action="store_true", help="solo la vista previa; no env\u00eda nada")
    rep_cmd.add_argument("--json", action="store_true")
    cr_cmd = sub.add_parser("creador")
    cr_sub = cr_cmd.add_subparsers(dest="accion", required=True)
    cr_sub.add_parser("borradores").add_argument("--json", action="store_true")
    for action_name in ("bajar", "subir"):
        sync_sub = cr_sub.add_parser(action_name)
        sync_sub.add_argument("slug")
        sync_sub.add_argument("--conservar", choices=("web", "local"))
        sync_sub.add_argument("--json", action="store_true")
    cr_sub.add_parser("modelos").add_argument("--json", action="store_true")
    cr_val = cr_sub.add_parser("validar")
    cr_val.add_argument("--dir", required=True)
    cr_val.add_argument("--json", action="store_true")
    cr_new = cr_sub.add_parser("nuevo")
    cr_new.add_argument("--dir", required=True)
    cr_new.add_argument("--id", required=True)
    cr_new.add_argument("--titulo", required=True)
    cr_new.add_argument("--familia", default="proceso", choices=naming.NORMA["familias"])
    cr_new.add_argument("--descripcion", default="")
    cr_new.add_argument("--json", action="store_true")
    cr_spec = cr_sub.add_parser("desde-spec")
    cr_spec.add_argument("--dir", required=True)
    cr_spec.add_argument("--json", action="store_true")
    cr_pkg = cr_sub.add_parser("empaquetar")
    cr_pkg.add_argument("--dir", required=True)
    cr_pkg.add_argument("--destino", required=True)
    cr_pkg.add_argument("--json", action="store_true")
    scaf_cmd = sub.add_parser("andamiar")
    scaf_cmd.add_argument("id")
    scaf_cmd.add_argument("variante", nargs="?")
    scaf_cmd.add_argument("--nombre")
    scaf_cmd.add_argument("--repo", default=".")
    scaf_cmd.add_argument("--aplicar", action="store_true")
    proj_cmd = sub.add_parser("proyectos")
    proj_cmd.add_argument("accion", nargs="?", choices=("agregar", "quitar", "buscar"))
    proj_cmd.add_argument("rutas", nargs="*")
    proj_cmd.add_argument("--todo", action="store_true", help="con quitar: retira tambi\u00e9n todo lo que puso uxyngraphar en el proyecto")
    proj_cmd.add_argument("--si", action="store_true", help="con quitar --todo: no preguntar")
    flows_cmd = sub.add_parser("flujos-guardados")
    flows_cmd.add_argument("accion", nargs="?", choices=("guardar", "aplicar", "borrar", "exportar", "importar", "publicar", "traer"))
    flows_cmd.add_argument("--simular", action="store_true", help="con publicar: solo la vista previa")
    flows_cmd.add_argument("args", nargs="*")
    flows_cmd.add_argument("--repo", default=".")
    flows_cmd.add_argument("--descripcion", default="")
    sc_cmd = sub.add_parser("accesos")
    sc_cmd.add_argument("tipos", nargs="?")
    sc_cmd.add_argument("--quitar", action="store_true")
    grp_cmd = sub.add_parser("grupos")
    grp_cmd.add_argument("accion", nargs="?", choices=("guardar", "borrar", "actualizar", "verificar", "matriz", "aplicar-flujo"))
    grp_cmd.add_argument("args", nargs="*")
    grp_cmd.add_argument("--json", action="store_true")
    comp_cmd = sub.add_parser("completado")
    comp_cmd.add_argument("shell", choices=("bash", "zsh", "fish", "powershell"))
    diag_cmd = sub.add_parser("diagnostico")
    diag_cmd.add_argument("--json", action="store_true")
    diag_cmd.add_argument("--anonimizar", action="store_true", help="la carpeta personal pasa a ~ y los proyectos se nombran por su carpeta")
    diag_cmd.add_argument("--sin-red", action="store_true", help="no consultar la \u00faltima versi\u00f3n publicada")
    int_cmd = sub.add_parser("integracion")
    int_cmd.add_argument("accion", nargs="?", choices=("agregar", "quitar"))
    int_cmd.add_argument("tipo", nargs="?", choices=("workflow", "precommit"))
    int_cmd.add_argument("--repo", default=".")
    for name in ("instalar", "actualizar", "quitar", "estado", "verificar", "indice", "flujo", "retirar", "deshacer"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--repo", default=".")
        if name == "instalar":
            cmd.add_argument("ids", nargs="+")
            cmd.add_argument("--base", help="sistema base: flujo.uxyn.json en trabajar_con con ese id")
        elif name == "actualizar":
            cmd.add_argument("ids", nargs="*")
            cmd.add_argument("--forzar", action="store_true")
        elif name == "quitar":
            cmd.add_argument("id")
            cmd.add_argument("--con-trabajo", action="store_true")
        elif name == "retirar":
            cmd.add_argument("--con-trabajo", action="store_true")
        elif name == "flujo":
            cmd.add_argument("accion_flujo", nargs="?", choices=("listar-presets", "guardar-como", "activar", "borrar"),
                             help="presets del proyecto en .uxyngraphar/flujos/ (sin acci\u00f3n: ver o editar flujo.uxyn.json)")
            cmd.add_argument("nombre_o_id", nargs="?", help="nombre (guardar-como) o id (activar|borrar)")
            cmd.add_argument("--descripcion", default="", help="descripci\u00f3n al guardar-como")
            cmd.add_argument("--modo", choices=spec.MODOS)
            cmd.add_argument("--leer")
            cmd.add_argument("--trabajar-con")
            cmd.add_argument("--secuencia")
        elif name == "deshacer":
            cmd.add_argument("--lista", action="store_true", help="solo lista los cambios que se pueden deshacer")
            cmd.add_argument("--respaldo", help="nombre del respaldo (de --lista); por defecto, el \u00faltimo cambio")
        elif name == "verificar":
            cmd.add_argument("--segundos", type=float, default=repo.SEGUNDOS_VERIFICAR,
                             help=f"l\u00edmite por verificaci\u00f3n (por defecto {repo.SEGUNDOS_VERIFICAR}); si se agota, c\u00f3digo 124")
            cmd.add_argument("--formato", choices=("texto", "json"), default="texto",
                             help="json: salida estable para CI (salida: 0 bien, 1 problemas, 2 error de ejecuci\u00f3n)")
            cmd.add_argument("--trabajos", type=int, default=1, help="verificaciones a la vez (por defecto 1)")
    sub.add_parser("mcp", help="servidor MCP (stdio, solo lectura) para tus agentes; lo arrancan ellos")
    conn_cmd = sub.add_parser("conexiones", help="conectar tus agentes (Claude Code, Codex, Cursor\u2026) con tus proyectos")
    conn_cmd.add_argument("accion", nargs="?", default="ver", choices=("ver", "conectar", "desconectar"), help="por defecto, ver")
    conn_cmd.add_argument("agente", nargs="?")
    conn_cmd.add_argument("proyectos", nargs="*")
    git_cmd = sub.add_parser("git", help="subir o no la carpeta de uxyngraphar a git en un proyecto")
    git_cmd.add_argument("accion", nargs="?", default="ver", choices=("ver", "ignorar", "subir"), help="por defecto, ver")
    git_cmd.add_argument("--repo", default=".")
    git_cmd.add_argument("--dejar-de-seguir", action="store_true",
                         help="con \u00abignorar\u00bb: adem\u00e1s saca del \u00edndice de git lo que ya segu\u00eda (no borra nada del disco)")
    bkp_cmd = sub.add_parser("respaldo", help="respaldo en GitHub de tus sistemas de gobernanza y tus flujos")
    bkp_cmd.add_argument("accion", nargs="?", default="ver",
                         choices=("ver", "token", "configurar", "probar", "ahora", "quitar", "si-toca"), help="por defecto, ver")
    bkp_cmd.add_argument("--sistema", help="el respaldo propio de este sistema (sin \u00e9l, el general)")
    bkp_cmd.add_argument("--repo", help="URL del repositorio de GitHub")
    bkp_cmd.add_argument("--frecuencia", choices=("cambio", "diaria", "semanal", "manual"))
    bkp_cmd.add_argument("--rama", help="rama (por defecto, la principal del repositorio)")
    link_cmd = sub.add_parser(
        "vinculador",
        help="núcleo motor: clasifica un acto y enruta a planificador o sistemas instalados",
    )
    link_sub = link_cmd.add_subparsers(dest="accion_vinculador", required=True)
    link_route = link_sub.add_parser("ruta", help="enruta un acto canónico")
    link_route.add_argument("--acto", required=True, help="acto canónico (crear, planificar, …)")
    link_route.add_argument("--repo", default=".")
    link_route.add_argument("--json", action="store_true")
    link_map = link_sub.add_parser("mapa", help="mapa de vínculos del proyecto")
    link_map.add_argument("--escribir", action="store_true", help="escribe .uxyngraphar/proceso/MAPA-DE-VINCULOS.md")
    link_map.add_argument("--repo", default=".")
    link_map.add_argument("--json", action="store_true")
    plan_cmd = sub.add_parser(
        "plan",
        help="núcleo motor: planes de implementación PLN-* con continuidad entre sesiones",
    )
    plan_sub = plan_cmd.add_subparsers(dest="accion_plan", required=True)
    plan_new = plan_sub.add_parser("nuevo")
    plan_new.add_argument("titulo")
    plan_new.add_argument("--slug", default="")
    plan_new.add_argument("--repo", default=".")
    plan_new.add_argument("--json", action="store_true")
    plan_approve = plan_sub.add_parser("aprobar")
    plan_approve.add_argument("id")
    plan_approve.add_argument("--humano", action="store_true", help="confirmación explícita de la persona")
    plan_approve.add_argument("--repo", default=".")
    plan_approve.add_argument("--json", action="store_true")
    for name, need_id in (
        ("listar", False),
        ("estado", True),
        ("siguiente", True),
        ("avanzar", True),
        ("derivar-lote", True),
        ("cerrar", True),
        ("indice", False),
    ):
        p = plan_sub.add_parser(name)
        if need_id:
            p.add_argument("id")
        p.add_argument("--repo", default=".")
        p.add_argument("--json", action="store_true")
    plan_block = plan_sub.add_parser("bloquear")
    plan_block.add_argument("id")
    plan_block.add_argument("--motivo", default="")
    plan_block.add_argument("--repo", default=".")
    plan_block.add_argument("--json", action="store_true")
    panel_cmd = sub.add_parser("panel")
    parser.comandos = list(sub.choices)
    panel_cmd.add_argument("--puerto", type=int, default=0)
    panel_cmd.add_argument("--no-abrir", "--fondo", dest="no_abrir", action="store_true")
    panel_cmd.add_argument("--bienvenida", action="store_true", help=argparse.SUPPRESS)
    panel_cmd.add_argument("--mantener", action="store_true", help="no cerrarlo solo aunque no quede ninguna pesta\u00f1a abierta")
    panel_cmd.add_argument("--primer-plano", action="store_true", help="atado a esta terminal (Ctrl+C lo cierra), con su registro a la vista")
    panel_cmd.add_argument("--cerrar", action="store_true", help="cierra el panel abierto en este equipo")
    return parser


# 1.x compatibility aliases
analizador = build_parser
