#!/usr/bin/env python3
"""Comandos de sistemas de uxyngraphar (los expone `uxyngraphar.py`).

Catálogo (aquí se crean y editan los sistemas):
  catalogo                                   lista los sistemas del catálogo y si validan
  crear <id> --titulo "…" --familia <f> [--descripcion "…"] [--piezas a,b] [--json]  sistema nuevo: núcleo + piezas (NOMENCLATURA.md)
  generar plantilla [--id X] [--familia F]   especificación JSON de partida para un sistema completo (GENERADOR.md)
  generar desde <spec.json|-> [--aplicar] [--json]   sistema completo desde la especificación (por defecto simula)
  generar pendientes <id> [--json]           qué le falta a un sistema (archivo:línea) y la siguiente acción
  validar [<id>…] [--completitud] [--json]   valida sistemas del catálogo; --completitud: piezas que tiene y que le faltan
  pieza <id> agregar|quitar <pieza>          añade una pieza estándar desde _base o la retira (y actualiza el manifiesto)
  extension <id> declarar <carpeta> <frase> [--json]   declara una carpeta propia en «extensiones» (no la toca)
  indice-sistema [<id>…]                     regenera el bloque de entrada del README de cada sistema
  nomenclatura                               status heredados del catálogo pendientes de pasar al vocabulario
  nomenclatura migrar [--repo RUTA] [--aplicar]   fichas de un proyecto al vocabulario de NOMENCLATURA.md (por defecto simula)
  version <id> mayor|menor|parche [--nota "…"]   sube la versión en el catálogo y añade su entrada al CHANGELOG.md
  construir <id>…|--todos --destino DIR      construye sistemas portátiles (con scripts/uxyn de _base e integridad.uxyn.json)
  sincronizar-comun                          copia scripts/uxyn de _base en cada sistema (copias locales, no versionadas)
  empaquetar <id>…|--todos --destino DIR     artefacto de cada sistema (<id>-<version>.zip reproducible, el que se publica)

Mis sistemas (los de tu catálogo local; nada de esto toca el servidor ni lo publicado):
  mis-sistemas [--json]                      tus sistemas por carpetas (las carpetas se organizan en el panel)
  eliminar <id>… [--si]                      los mueve a la papelera (recuperables); avisa si están instalados en proyectos
  papelera [vaciar [ENTRADA] --si] [--json]  lo que hay en la papelera; vaciar: lo borra para siempre
  restaurar <entrada|id>                     devuelve un sistema de la papelera al catálogo (y a su carpeta)
  duplicar <id> <nuevo-id> --titulo "…"      copia con otro id (prefijos de fichas nuevos)
  renombrar <id> [<nuevo-id>] --titulo "…"   cambia el título; con otro id, crea el nuevo y el anterior va a la papelera
  archivar <id>… · desarchivar <id>…         los oculta del Taller (o los devuelve) sin borrar nada

Creador (borradores de la web ↔ catálogo local; CREADOR en GENERADOR.md):
  creador borradores [--json]                tus borradores del Creador web y si ya están en este equipo
  creador bajar <borrador> [--conservar web|local] [--json]   trae el borrador al catálogo local
  creador subir <id> [--conservar web|local] [--json]         sube el sistema del catálogo local a su borrador web
                                             (ante un conflicto muestra las diferencias y no toca nada sin --conservar)
  creador modelos [--json]                   IA de este equipo: Ollama, LM Studio y tus suscripciones (Claude Code, Codex, Copilot, Qwen)
  creador validar|nuevo|desde-spec|empaquetar --dir DIR …   puente del servidor: un sistema suelto en DIR (JSON)

Servidor de sistemas de gobernanza (el instalador llega vacío: los sistemas se buscan y se traen de aquí):
  buscar [TEXTO] [--familia F] [--json]      busca en el servidor (sin red, en el último índice guardado)
  info <[editor/]id[@X.Y.Z]> [--json]        ficha de un sistema del servidor y sus versiones
  traer <[editor/]id[@X.Y.Z]>…               lo descarga a la caché local (luego «instalar» lo usa sin red)
  publicar <id>…|--todos [--simular]         sube la versión del catálogo local al servidor (necesita sesión)
  iniciar-sesion [--equipo NOMBRE] [--no-abrir]   conecta este equipo con tu cuenta (apruebas el código en la web)
  cerrar-sesion                              desconecta este equipo (y revoca la sesión en el servidor)
  sesion ver|guardar <token>|borrar          quién eres en este equipo; guardar: token de automatización (CI)
  sincronizar [--json]                       trae a la caché tu biblioteca (lo obtenido, comprado y tuyo); no toca los repos
  cache [limpiar]                            sistemas traídos y el índice guardado
  reportar <[editor/]id> --tipo problema|mejora|duda --texto "…"|- [--repo RUTA] [--si|--simular] [--json]
                                             cuenta al autor qué falla o falta (enseña antes lo que se envía)

Repo (RUTA = raíz de la app; por defecto, el directorio actual):
  instalar <id>… [--repo RUTA] [--base id]   instala en RUTA/.uxyngraphar/sistemas-de-gobernanza/<id>/ (--base: se aplica en cada pedido)
  actualizar [<id>…] [--repo RUTA] [--forzar] actualiza o repara; nunca toca .uxyngraphar/trabajo/
  quitar <id> [--repo RUTA] [--con-trabajo]  quita el sistema (y su trabajo solo si se pide)
  estado [--repo RUTA]                       instalados, versiones, integridad, actualizaciones
  verificar [--repo RUTA] [--segundos N] [--formato texto|json] [--trabajos N]   verificaciones de cada sistema
                                             (0 bien, 1 problemas, 2 error de ejecución; límite por defecto: 300 s)
  indice [--repo RUTA]                       regenera indice.uxyn.md, el bloque de AGENTES.md y flujo.uxyn.json si falta
  andamiar <id> [<variante> --nombre N] [--repo RUTA] [--aplicar]   andamiaje del sistema en el proyecto (simula; nunca sobrescribe)
  flujo [--repo RUTA] [--modo M] [--leer a,b] [--trabajar-con id|-] [--secuencia a,b]   ver o cambiar flujo.uxyn.json (persona)
  flujo listar-presets|guardar-como NOMBRE|activar ID|borrar ID [--repo RUTA] [--descripcion T]
                                             presets del proyecto (.uxyngraphar/flujos/); activar escribe el flujo.uxyn.json activo
  grupos [guardar NOMBRE RUTA…|borrar NOMBRE|actualizar NOMBRE|verificar NOMBRE|matriz NOMBRE|aplicar-flujo NOMBRE ID]
                                             repos que forman un sistema y se gestionan a la vez
  completado bash|zsh|fish|powershell        script de autocompletado (añádelo al perfil de tu shell)
  diagnostico [--json] [--anonimizar] [--sin-red]   informe del equipo y de los proyectos (para entender o pegar en una incidencia)
  integracion [agregar|quitar workflow|precommit] [--repo RUTA]   workflow de CI y gancho pre-commit de «verificar» (opcionales)
  deshacer [--repo RUTA] [--lista] [--respaldo NOMBRE]   devuelve el proyecto a antes del último cambio (o del elegido)
  retirar [--repo RUTA] [--con-trabajo]      quita uxyngraphar del proyecto (el trabajo propio se conserva)
  git [ignorar|subir] [--repo RUTA] [--dejar-de-seguir]   subir o no la carpeta .uxyngraphar/ a git (sin acción: cómo está)

Este equipo:
  proyectos [agregar RUTA…|quitar RUTA [--todo] [--si]|buscar RUTA]   proyectos que gestiona el panel
                                             quitar: solo de la lista; con --todo retira además lo que puso uxyngraphar
  flujos-guardados [guardar NOMBRE --repo RUTA|aplicar ID RUTA…|borrar ID|exportar ID|importar ARCHIVO|publicar ID|traer EDITOR/FLUJO]   flujos reutilizables y publicables
  respaldo [ver|token|configurar|probar|ahora|quitar] [--sistema ID] [--repo URL] [--frecuencia cambio|diaria|semanal|manual]
                                             respaldo en GitHub de tus sistemas y flujos (token: se pide o UXYNGRAPHAR_GITHUB_TOKEN)
  accesos [menu,escritorio,barra|--quitar]   accesos directos al panel (sin argumentos: los disponibles)
  panel [--puerto N] [--no-abrir] [--mantener] [--primer-plano] [--cerrar]   panel del navegador, independiente de la terminal
                                             (se cierra solo sin pestañas abiertas; --cerrar lo cierra)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import path_motor  # noqa: E402,F401

import andamiaje  # noqa: E402
import casa  # noqa: E402
import catalogo  # noqa: E402
import remoto  # noqa: E402
import generador  # noqa: E402
import nomenclatura  # noqa: E402
import especificacion as esp  # noqa: E402
import generar  # noqa: E402
import repo  # noqa: E402
import transaccion  # noqa: E402


from .cli_parser import analizador  # noqa: E402
from .cli_commands import (  # noqa: E402
    CON_REPO, _implementado, _imprimir_pendientes, _json, _lista, _repo_inexistente, _responde_si, cmd_andamiar, cmd_creador, cmd_estado, cmd_flujo, cmd_generar, cmd_grupos, cmd_validar, cmd_verificar, cmd_vocabulario,
)
from .cli_device import (  # noqa: E402
    _ayuda_token, _ids_o_todos, _no_reconocidos, _subanalizador, _token_github, cmd_accesos, cmd_conexiones, cmd_flujos_guardados, cmd_git, cmd_importar, cmd_mcp, cmd_panel, cmd_proyectos, cmd_respaldo,
)
from .cli_server import (  # noqa: E402
    cmd_servidor, cmd_sincronizar, cmd_reportar, cmd_iniciar_sesion, cmd_sesion_ver, CAMBIAN, cmd_mis_sistemas,
)

def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    p = analizador()
    if argv and not argv[0].startswith("-") and argv[0] not in p.comandos:
        import difflib
        parecidos = difflib.get_close_matches(argv[0], p.comandos, n=3)
        print(f"error: comando desconocido «{argv[0]}»" + (f"; ¿quisiste decir {' o '.join(parecidos)}?" if parecidos else "")
              + "\nLa lista de comandos: uxyngraphar --help", file=sys.stderr)
        return 2
    a, sobrantes = p.parse_known_args(argv)
    if sobrantes:
        return _no_reconocidos(p, a, sobrantes)
    accion = ("nomenclatura migrar" if a.cmd == "nomenclatura" and getattr(a, "accion", None) == "migrar" and a.aplicar
              else "flujo" if a.cmd == "flujo" and (a.modo or a.leer or a.secuencia or a.trabajar_con
                                                    or getattr(a, "accion_flujo", None) in ("guardar-como", "activar", "borrar"))
              else f"git {a.accion}" if a.cmd == "git" and a.accion != "ver"
              else a.cmd if a.cmd in CAMBIAN else "")
    try:
        return _con_auditoria(a, accion)
    finally:
        if a.cmd not in SIN_RESPALDO_AUTO and not a.cmd.startswith("_"):
            # si toca respaldo en GitHub (lo cambiado desde el último), se hace en otro proceso: no hace esperar
            __import__("respaldo_github").lanzar_en_fondo()


SIN_RESPALDO_AUTO = {"respaldo", "mcp", "panel", "completado", "version", "autoactualizar", "usar", "reparar", "desinstalar"}


def _con_auditoria(a, accion: str) -> int:
    if not accion:
        return _main(a)
    import auditoria
    proyecto = str(Path(a.repo).resolve()) if getattr(a, "repo", None) else ""
    ids = list(getattr(a, "ids", None) or ([a.id] if getattr(a, "id", None) else []))
    try:
        codigo = _main(a)
    except BaseException as e:
        auditoria.registrar(accion, proyecto, ids, error=f"{type(e).__name__}: {e}")
        raise
    auditoria.registrar(accion, proyecto, ids, error="" if codigo == 0 else f"código {codigo}")
    return codigo


def _main(a) -> int:
    falta = _repo_inexistente(a)
    if falta:
        print(f"error: {falta}", file=sys.stderr)
        return 2 if a.cmd == "verificar" else 1   # verificar: 2 es «no se pudo ejecutar» (ESPECIFICACION.md)
    try:
        if a.cmd in ("catalogo", "validar"):
            return cmd_validar(a)
        if a.cmd == "crear":
            ruta = catalogo.crear(a.id, a.titulo, a.descripcion, familia=a.familia, piezas=_lista(a.piezas))
            if a.json:
                _json({"ruta": str(ruta), "pendientes": generador.pendientes(a.id)})
            else:
                print(ruta)
                print(f"Rellena los marcadores {{{{…}}}}; «uxyngraphar generar pendientes {a.id}» dice dónde y qué sigue.")
        elif a.cmd == "importar":
            return cmd_importar(a)
        elif a.cmd == "pieza":
            hacer = catalogo.agregar_pieza if a.accion == "agregar" else catalogo.quitar_pieza
            errores = hacer(a.id, a.pieza)
            print(f"{a.id}: pieza «{a.pieza}» {'agregada' if a.accion == 'agregar' else 'quitada'}"
                  + "".join(f"\n  pendiente: {e}" for e in errores))
        elif a.cmd == "extension":
            errores = catalogo.declarar_extension(a.id, a.carpeta, a.frase)
            if a.json:
                _json({"id": a.id, "carpeta": a.carpeta.strip().strip("/"), "errores": errores})
            else:
                print(f"{a.id}: «{a.carpeta.strip().strip('/')}» declarada en «extensiones»"
                      + "".join(f"\n  pendiente: {e}" for e in errores))
        elif a.cmd == "indice-sistema":
            for pid in a.ids or [m["id"] for m in catalogo.listar()]:
                print(f"{pid}: {'README actualizado' if catalogo.indice_sistema(pid) else 'al día'}")
        elif a.cmd == "nomenclatura" and a.accion == "migrar":
            return cmd_vocabulario(a)
        elif a.cmd == "nomenclatura":
            heredados = [(m["id"], h) for m in catalogo.listar() for h in m["heredados"]]
            for pid, h in heredados:
                print(f"{pid}: {h}")
            if not heredados:
                import i18n
                print(i18n.t("cli.out.naming_clean", domain="cli"))
        elif a.cmd == "sincronizar-comun":
            import i18n
            cambiados = catalogo.sincronizar_comun()
            print(i18n.t("cli.out.sync_shared_done", domain="cli", items=", ".join(cambiados)) if cambiados
                  else i18n.t("cli.out.sync_shared_clean", domain="cli"))
        elif a.cmd == "version":
            print(catalogo.versionar(a.id, a.nivel, nota=a.nota))
        elif a.cmd in ("mis-sistemas", "eliminar", "papelera", "restaurar", "duplicar", "renombrar", "archivar", "desarchivar"):
            return cmd_mis_sistemas(a)
        elif a.cmd == "construir":
            for pid in _ids_o_todos(a):
                print(catalogo.construir(pid, Path(a.destino)))
        elif a.cmd in ("empaquetar", "buscar", "info", "traer", "publicar", "sesion", "cache", "iniciar-sesion", "cerrar-sesion",
                       "sincronizar"):
            return cmd_servidor(a)
        elif a.cmd == "instalar":
            import i18n
            print(i18n.t("cli.out.installed", domain="cli", items=", ".join(repo.instalar(Path(a.repo), a.ids, sistema_base=a.base)))
                  + (f" · sistema base: {a.base}" if a.base else ""))
        elif a.cmd == "actualizar":
            import i18n
            hechos = repo.actualizar(Path(a.repo), a.ids or None, forzar=a.forzar)
            print(i18n.t("cli.out.updated", domain="cli", items=", ".join(hechos) or i18n.t("cli.out.nothing_to_update", domain="cli")))
            import vocabulario
            pendientes = vocabulario.pendientes(Path(a.repo).resolve())
            if pendientes:
                print(f"aviso: {pendientes} fichas usan status que los sistemas ya no tienen; para pasarlas al vocabulario nuevo:\n"
                      f"  uxyngraphar nomenclatura migrar --repo {Path(a.repo).resolve()}   (simula; añade --aplicar)")
        elif a.cmd == "quitar":
            import i18n
            repo.quitar(Path(a.repo), a.id, a.con_trabajo)
            suffix = i18n.t("cli.out.removed_with_work" if a.con_trabajo else "cli.out.removed_keep_work", domain="cli")
            print(i18n.t("cli.out.removed", domain="cli", id=a.id) + suffix)
        elif a.cmd == "indice":
            generar.regenerar(Path(a.repo).resolve())
            print(generar.indice(Path(a.repo).resolve()))
        elif a.cmd == "grupos":
            return cmd_grupos(a)
        elif a.cmd == "completado":
            import completado
            print(completado.script(a.shell), end="")
        elif a.cmd == "diagnostico":
            import diagnostico
            datos = diagnostico.informe(red=not a.sin_red)
            datos = diagnostico.anonimizar(datos) if a.anonimizar else datos
            _json(datos) if a.json else print(diagnostico.texto(datos), end="")
        elif a.cmd == "integracion":
            import integracion
            raiz = Path(a.repo).resolve()
            if a.accion and not a.tipo:
                raise ValueError("indica workflow o precommit")
            if a.accion == "agregar":
                print(f"añadido: {integracion.agregar(raiz, a.tipo)}")
            elif a.accion == "quitar":
                print("quitado" if integracion.quitar(raiz, a.tipo) else "no estaba (o no es de uxyngraphar)")
            else:
                for tipo, puesto in integracion.estado(raiz).items():
                    print(f"{tipo}\t{'puesto' if puesto else '-'}")
        elif a.cmd == "deshacer":
            raiz = Path(a.repo).resolve()
            if a.lista:
                respaldos = transaccion.listar(raiz)
                for r in respaldos:
                    print(f"{r['nombre']}\t{r['fecha']}\tantes de: {r['motivo']}")
                if not respaldos:
                    import i18n
                    print(i18n.t("cli.out.no_undo", domain="cli", root=raiz))
                return 0
            r = transaccion.deshacer(raiz, a.respaldo)
            print(f"deshecho: {r['motivo']} ({r['fecha']}); para volver a como estaba: uxyngraphar deshacer --repo {raiz}")
        elif a.cmd == "retirar":
            import desinstalacion
            import i18n
            r = desinstalacion.retirar_de_proyecto(a.repo, a.con_trabajo)
            print(i18n.t("cli.out.detached", domain="cli"))
            for h in r["hechos"]:
                print(f"  {h}")
            if not a.con_trabajo:
                print(i18n.t("cli.out.work_kept", domain="cli"))
        else:
            return {"generar": cmd_generar, "creador": cmd_creador, "reportar": cmd_reportar, "estado": cmd_estado, "verificar": cmd_verificar, "flujo": cmd_flujo, "andamiar": cmd_andamiar,
                    "panel": cmd_panel, "proyectos": cmd_proyectos, "mcp": cmd_mcp, "conexiones": cmd_conexiones,
                    "git": cmd_git, "respaldo": cmd_respaldo, "flujos-guardados": cmd_flujos_guardados, "accesos": cmd_accesos}[a.cmd](a)
    except (ValueError, FileNotFoundError, FileExistsError, transaccion.ProyectoOcupado,
            remoto.SinServidor, remoto.NoEncontrado) as e:
        _imprimir_error(e)
        return 1
    except OSError as e:   # permisos, disco lleno, sesión rechazada…: un mensaje en español, no un traceback
        _imprimir_error(e)
        return 1
    return 0


def _imprimir_error(e: BaseException) -> None:
    """`error: …` y, si lo que falta es una IA, qué opciones hay y dónde se configuran."""
    import ia_local
    mensaje = casa.mensaje_de_error(e)
    print(f"error: {mensaje}", file=sys.stderr)
    ayuda = ia_local.ayuda_sin_ia(mensaje)
    if ayuda:
        print(ayuda, file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
