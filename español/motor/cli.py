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
  construir <id>…|--todos --destino DIR      construye sistemas portátiles (con scripts/comun de _base e INTEGRIDAD.json)
  sincronizar-comun                          copia scripts/comun de _base en cada sistema (copias locales, no versionadas)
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
  instalar <id>… [--repo RUTA] [--base id]   instala en RUTA/uxyngraphar/sistemas-de-gobernanza/<id>/ (--base: se aplica en cada pedido)
  actualizar [<id>…] [--repo RUTA] [--forzar] actualiza o repara; nunca toca uxyngraphar/trabajo/
  quitar <id> [--repo RUTA] [--con-trabajo]  quita el sistema (y su trabajo solo si se pide)
  estado [--repo RUTA]                       instalados, versiones, integridad, actualizaciones
  verificar [--repo RUTA] [--segundos N] [--formato texto|json] [--trabajos N]   verificaciones de cada sistema
                                             (0 bien, 1 problemas, 2 error de ejecución; límite por defecto: 300 s)
  indice [--repo RUTA]                       regenera INDICE.md, el bloque de AGENTES.md y FLUJO.json si falta
  andamiar <id> [<variante> --nombre N] [--repo RUTA] [--aplicar]   andamiaje del sistema en el proyecto (simula; nunca sobrescribe)
  flujo [--repo RUTA] [--modo M] [--leer a,b] [--trabajar-con id|-] [--secuencia a,b]   ver o cambiar FLUJO.json (persona)
  grupos [guardar NOMBRE RUTA…|borrar NOMBRE|actualizar NOMBRE|verificar NOMBRE|matriz NOMBRE|aplicar-flujo NOMBRE ID]
                                             repos que forman un sistema y se gestionan a la vez
  completado bash|zsh|fish|powershell        script de autocompletado (añádelo al perfil de tu shell)
  diagnostico [--json] [--anonimizar] [--sin-red]   informe del equipo y de los proyectos (para entender o pegar en una incidencia)
  integracion [agregar|quitar workflow|precommit] [--repo RUTA]   workflow de CI y gancho pre-commit de «verificar» (opcionales)
  deshacer [--repo RUTA] [--lista] [--respaldo NOMBRE]   devuelve el proyecto a antes del último cambio (o del elegido)
  retirar [--repo RUTA] [--con-trabajo]      quita uxyngraphar del proyecto (el trabajo propio se conserva)
  git [ignorar|subir] [--repo RUTA] [--dejar-de-seguir]   subir o no la carpeta uxyngraphar/ a git (sin acción: cómo está)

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

sys.path.insert(0, str(Path(__file__).resolve().parent))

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


def _lista(texto: str | None) -> list[str] | None:
    return None if texto is None else [x.strip() for x in texto.split(",") if x.strip()]


# Comandos cuyo --repo tiene que existir: un error de dedo no puede pasar por «sin sistemas» ni crear una carpeta nueva.
CON_REPO = {"instalar", "actualizar", "quitar", "estado", "verificar", "indice", "flujo", "retirar", "deshacer", "andamiar",
            "integracion"}


def _repo_inexistente(a) -> str:
    """Mensaje de error si el --repo del comando no es una carpeta existente; vacío si vale."""
    necesita = a.cmd in CON_REPO or (a.cmd == "nomenclatura" and a.accion == "migrar") or \
        (a.cmd == "flujos-guardados" and a.accion == "guardar")
    ruta = Path(str(getattr(a, "repo", "") or ".")).expanduser()
    if not necesita or os.path.isdir(ruta):
        return ""
    return f"no existe la carpeta del proyecto: {ruta}" + (" (es un archivo)" if os.path.isfile(ruta) else "")


def cmd_flujo(a) -> int:
    raiz = Path(a.repo).resolve()
    generar.flujo_inicial(raiz)
    flujo = generar.leer_flujo(raiz)
    cambios = {"modo": a.modo, "leer_por_defecto": _lista(a.leer), "secuencia": _lista(a.secuencia)}
    if a.trabajar_con is not None:
        cambios["trabajar_con"] = None if a.trabajar_con == "-" else a.trabajar_con
    cambios = {k: v for k, v in cambios.items() if v is not None}
    if cambios:
        errores = generar.guardar_flujo(raiz, {**flujo, **cambios})
        if errores:
            print("FLUJO.json no cambió:\n  " + "\n  ".join(errores), file=sys.stderr)
            return 1
        flujo = generar.leer_flujo(raiz)
    print(json.dumps(flujo, ensure_ascii=False, indent=2))
    return 0


def cmd_estado(a) -> int:
    filas = repo.estado(Path(a.repo).resolve())
    if not filas:
        print("(sin sistemas instalados)")
    for e in filas:
        marca = "íntegro" if e["integro"] else "ALTERADO"
        extra = f" → {e['catalogo']} disponible" if e["actualizable"] else ""
        print(f"{e['id']}\t{e['version']}\t{marca}{extra}")
    return 0


def cmd_verificar(a) -> int:
    raiz = Path(a.repo).resolve()
    resultados = repo.verificar(raiz, a.segundos, max(1, a.trabajos))
    codigo = repo.codigo_verificacion(resultados)
    if a.formato == "json":   # formato estable: ESPECIFICACION.md, «verificar --formato json»
        _json({"formato": 1, "repo": str(raiz), "codigo": codigo, "resultados": resultados})
        return codigo
    if not resultados:
        print("No hay nada que verificar: ningún sistema instalado en este proyecto declara verificaciones.")
    for r in resultados:
        print(f"[{'ok' if r['codigo'] == 0 else 'FALLA'}] {r['sistema']} · {r['verificacion']}\n{r['salida']}\n")
    return codigo


def cmd_andamiar(a) -> int:
    raiz = Path(a.repo).resolve()
    if not a.variante:
        variantes = andamiaje.variantes(raiz, a.id)
        for nombre, d in variantes.items():
            print(f"{nombre}\t{d['destino']}\t{d['descripcion']}")
        if not variantes:
            print(f"«{a.id}» no trae andamiaje: no hay variantes que crear en el proyecto.")
        return 0
    if not a.nombre:
        print("error: falta --nombre", file=sys.stderr)
        return 1
    if not a.aplicar:
        for rel, existe in andamiaje.simular(raiz, a.id, a.variante, a.nombre):
            print(f"{'existe, se omitiría' if existe else 'crearía'}: {rel}")
        print("(simulación: añade --aplicar para crear)")
        return 0
    creados, omitidos = andamiaje.aplicar(raiz, a.id, a.variante, a.nombre)
    print("\n".join([*(f"creado: {r}" for r in creados), *(f"omitido (ya existe): {r}" for r in omitidos)]) or "(nada que crear)")
    return 0


def _responde_si(pregunta: str, sin_respuesta: str) -> bool:
    """Pregunta «[s/N]». Sin nadie que conteste (fin de la entrada: en Windows, NUL parece una terminal) no sigue: error
    con `sin_respuesta`, que dice cómo confirmarlo sin preguntar."""
    try:
        return input(pregunta).strip().lower() in ("s", "si", "sí")
    except EOFError:
        print()
        raise ValueError(sin_respuesta) from None


def _json(datos) -> None:
    print(json.dumps(datos, ensure_ascii=False, indent=2))


def _imprimir_pendientes(p: dict) -> None:
    print(f"{p['id']}: {'listo' if p['listo'] else 'pendiente'}")
    for e in p["errores"]:
        print(f"  error: {e}")
    for x in p["marcadores"]:
        print(f"  rellenar {x['archivo']}:{x['linea']}  {x['marcador']}")
    for pieza in p["faltan_recomendadas"]:
        print(f"  pieza recomendada: {pieza}")
    for aviso in p["avisos"]:
        print(f"  aviso: {aviso}")
    print(f"siguiente: {p['siguiente']}")


def cmd_generar(a) -> int:
    if a.accion == "plantilla":
        _json(generador.plantilla_spec(a.id, a.familia))
        return 0
    if a.accion == "pendientes":
        p = generador.pendientes(a.id)
        _json(p) if a.json else _imprimir_pendientes(p)
        return 0 if p["listo"] else 1
    texto = sys.stdin.read() if a.spec == "-" else Path(a.spec).read_text(encoding="utf-8")
    try:
        spec = json.loads(texto)
    except json.JSONDecodeError as e:
        raise ValueError(f"la especificación {casa.mensaje_de_error(e)}") from e
    r = generador.desde_spec(spec, aplicar=a.aplicar)
    if a.json:
        _json(r)
    else:
        for e in r["errores"]:
            print(f"error: {e}")
        for aviso in r["avisos"]:
            print(f"aviso: {aviso}")
        if r["errores"]:
            print("No se generó nada: corrige la especificación y vuelve a ejecutar.")
        elif r["aplicado"]:
            print(f"creado: {r['ruta']}\nsiguiente: uxyngraphar generar pendientes {r['id']}")
        else:
            print("\n".join(f"crearía: {r['id']}/{x}" for x in r["archivos"]))
            print("(simulación: añade --aplicar para crearlo)")
    return 1 if r["errores"] else 0


def cmd_creador(a) -> int:
    import creador
    try:
        if a.accion == "borradores":
            filas = creador.borradores()
            if a.json:
                _json(filas)
            for f in [] if a.json else filas:
                aqui = "en este equipo" if f.get("en_equipo") else "solo en la web"
                local, web = f.get("revision_equipo"), f.get("revision")
                if f.get("en_equipo") and isinstance(local, int) and isinstance(web, int) and web > local:
                    aqui += f", con la revisión {local}: la web tiene cambios (uxyngraphar creador bajar {f.get('slug')})"
                print(f"{f.get('slug')}\trevisión {f.get('revision')}\t{f.get('titulo', '')}\t({aqui})")
            if not filas and not a.json:
                print("No tienes borradores en el Creador web.")
            return 0
        if a.accion in ("bajar", "subir"):
            r = (creador.bajar if a.accion == "bajar" else creador.subir)(a.slug, a.conservar)
            if a.json:
                _json(r)
            else:
                print({"al_dia": f"{a.slug}: ya estaba al día (revisión {r['revision']})",
                       "conservado_local": f"{a.slug}: se conserva tu versión local; «creador subir {a.slug}» la lleva a la web",
                       "subido": f"{a.slug}: subido a la web (revisión {r['revision']})"}.get(
                    r["accion"], f"{a.slug}: en el catálogo local ({r.get('ruta')}), revisión {r['revision']}"))
            return 0
        if a.accion == "modelos":
            import ia_local
            modelos = ia_local.modelos()
            if a.json:
                _json(modelos)
            for m in [] if a.json else modelos:
                print(f"{m['proveedor']}\t{m['nombre'] + ' (tu suscripción)' if m.get('suscripcion') else m['modelo']}")
            if not modelos and not a.json:
                print("Ningún modelo local responde (arranca Ollama o el servidor de LM Studio) "
                      "ni hay CLI de suscripción instalada (claude, codex, copilot, qwen).")
            if not a.json and any(m.get("suscripcion") for m in modelos):
                print("Avisos de términos de cada suscripción: panel › Conexiones (o «ia_local.SUSCRIPCIONES»).")
            return 0
    except creador.Conflicto as e:
        if a.json:
            _json({"conflicto": True, "slug": e.slug, "revision_web": e.revision_web, "diferencias": e.diferencias})
        else:
            print(f"conflicto: {e}", file=sys.stderr)
            for d in e.diferencias:
                print(f"\n— {d['ruta']} ({d['cambio']})\n{d['diff']}")
        return 3
    carpeta = Path(a.dir)
    if a.accion == "validar":
        r = creador.validar(carpeta)
        _json(r)
        return 0 if r["valido"] else 1
    if a.accion == "nuevo":
        _json(creador.nuevo(carpeta, a.id, a.titulo, a.familia, a.descripcion))
        return 0
    if a.accion == "desde-spec":
        r = creador.desde_spec(carpeta, creador.json_de_entrada(sys.stdin.read()))
        _json(r)
        return 1 if r["errores"] else 0
    _json(creador.empaquetar(carpeta, Path(a.destino)))
    return 0


def _implementado(pid: str) -> dict:
    import implementado
    return implementado.evaluar(catalogo.carpeta(pid))


def cmd_validar(a) -> int:
    filas = [m for m in catalogo.listar() if a.cmd == "catalogo" or not a.ids or m["id"] in a.ids]
    exigir = getattr(a, "implementado", False)
    imp = {m["id"]: _implementado(m["id"]) for m in filas} if exigir else {}
    falla = any(m["errores"] for m in filas) or any(not r["implementado"] for r in imp.values())
    if getattr(a, "json", False):
        _json([{"id": m["id"], "version": m["version"], "titulo": m["titulo"], "errores": m["errores"], "avisos": m.get("avisos", []),
                **({"completitud": catalogo.completitud(m["id"])} if a.completitud else {}),
                **({"implementado": imp[m["id"]]} if exigir else {})} for m in filas])
        return 1 if falla else 0
    pedidos = [] if a.cmd == "catalogo" else list(a.ids or [])
    desconocidos = [i for i in pedidos if i not in {m["id"] for m in filas}]
    if desconocidos:
        print(f"no están en el catálogo local: {', '.join(desconocidos)} (míralos con: uxyngraphar catalogo)", file=sys.stderr)
    if not filas and not pedidos:
        print("El catálogo local está vacío: crea un sistema con «uxyngraphar crear <id> --titulo … --familia …» "
              "o trae uno con «uxyngraphar creador bajar <borrador>».")
    for m in filas:
        print(f"{m['id']}\t{m.get('version') or '—'}\t{m.get('titulo') or '(sin título)'}" + ("" if not m["errores"] else "\n  ERRORES: " + "; ".join(m["errores"]))
              + "".join(f"\n  aviso: {x}" for x in m.get("avisos", [])))
        if getattr(a, "completitud", False):
            c = catalogo.completitud(m["id"])
            print(f"  piezas: {', '.join(c['piezas']) or '(solo núcleo)'}"
                  + (f"\n  recomendadas que faltan: {', '.join(c['faltan_recomendadas'])}" if c["faltan_recomendadas"] else "")
                  + (f"\n  extensiones: {', '.join(c['extensiones'])}" if c["extensiones"] else ""))
        if exigir:
            r = imp[m["id"]]
            print("  Implementado ✓" if r["implementado"] else f"  NO IMPLEMENTADO ({len(r['errores'])}):"
                  + "".join(f"\n    - {x}" for x in r["errores"]))
            for x in r["avisos"]:
                print(f"  aviso de calidad: {x}")
    return 1 if desconocidos or falla else 0


def cmd_grupos(a) -> int:
    import grupos
    if a.accion and not a.args:
        raise ValueError(f"grupos {a.accion}: falta el nombre del grupo")
    if a.accion == "guardar":
        print("\n".join(f"{a.args[0]}: {r}" for r in grupos.guardar(a.args[0], a.args[1:])))
        return 0
    if a.accion == "borrar":
        grupos.borrar(a.args[0])
        print(f"grupo borrado: {a.args[0]}")
        return 0
    if a.accion == "matriz":
        m = grupos.matriz(a.args[0])
        if a.json:
            _json(m)
            return 0
        print("sistema\t" + "\t".join(r["nombre"] for r in m["repos"]))
        for pid in m["sistemas"]:
            celdas = [r["sistemas"].get(pid) for r in m["repos"]]
            print(pid + "\t" + "\t".join("—" if not c else c["version"] + ("" if c["integro"] else "!") + ("↑" if c["actualizable"] else "") for c in celdas))
        return 0
    if a.accion in ("actualizar", "verificar", "aplicar-flujo"):
        if a.accion == "aplicar-flujo" and len(a.args) < 2:
            raise ValueError("grupos aplicar-flujo NOMBRE ID")
        filas = (grupos.actualizar(a.args[0]) if a.accion == "actualizar" else grupos.verificar(a.args[0]) if a.accion == "verificar"
                 else grupos.aplicar_flujo(a.args[0], a.args[1]))
        if a.json:
            _json(filas)
        for f in filas if not a.json else []:
            detalle = f.get("error") or (", ".join(f.get("actualizados", [])) or "al día") if a.accion == "actualizar" else \
                f.get("error") or (("con problemas" if f.get("codigo") else "bien") + (f" · contratos {f['contratos']}" if f.get("contratos") else ""))
            print(f"{f.get('nombre') or Path(f['ruta']).name}: {detalle}")
        return 1 if any(f.get("error") or f.get("codigo") for f in filas) else 0
    lista = grupos.listar()
    for nombre, rutas in lista.items():
        print(f"{nombre}\t" + ", ".join(Path(r).name for r in rutas))
    if not lista:
        print("No tienes grupos. Crea uno con «uxyngraphar grupos guardar NOMBRE RUTA…».")
    return 0


def cmd_vocabulario(a) -> int:
    import vocabulario
    raiz = Path(a.repo).resolve()
    if not a.aplicar:
        cambios = vocabulario.plan(raiz)
        for c in cambios:
            movida = f" → {c['destino']}" if c["destino"] != c["origen"] else ""
            print(f"{c['sistema']}: {c['ficha']} «{c['antes']}» → «{c['despues']}»{movida}")
        print(f"{len(cambios)} fichas por migrar" + ("\n(simulación: añade --aplicar)" if cambios else " (todo está en el vocabulario nuevo)"))
        return 0
    r = vocabulario.aplicar(raiz)
    print(f"{len(r['cambios'])} fichas migradas" + (f"; respaldo en {r['respaldo']}" if r["respaldo"] else ""))
    return 0


def cmd_proyectos(a) -> int:
    import proyectos
    if a.accion in ("agregar", "quitar") and not a.rutas:
        raise ValueError(f"proyectos {a.accion}: indica al menos una carpeta")
    if a.accion == "agregar":
        registrados = proyectos.listar()
        ya = [os.path.isdir(Path(r).expanduser()) and proyectos.registrado(str(Path(r).expanduser()), registrados) for r in a.rutas]
        for r, estaba in zip(proyectos.agregar(a.rutas), ya, strict=True):
            print(f"ya estaba en la lista: {r}" if estaba else f"añadido: {r}")
    elif a.accion == "quitar":
        import quitar_proyecto as qp
        for r in a.rutas:
            ruta = str(Path(r).expanduser().resolve())
            estaba = proyectos.registrado(ruta)
            if not estaba and not getattr(a, "todo", False):
                raise ValueError(f"no está en la lista de proyectos: {r}")
            if getattr(a, "todo", False):
                p = qp.plan(ruta)
                print(f"Quitar todo lo de uxyngraphar de {p['ruta']}:")
                for linea in [*(f"  borrar  {x}" for x in p["borrar"]), *(f"  editar  {x}" for x in p["editar"]),
                              *(f"  respaldar (lo modificaste) {x}" for x in p["respaldar"]),
                              *(f"  conservar {x}" for x in p["ajenos"] + p["conservar"])]:
                    print(linea)
                if not p["existe"]:
                    print("  la carpeta ya no existe: solo se quita de la lista")
                if not a.si:
                    if not sys.stdin.isatty():
                        raise ValueError("quitar todo cambia archivos del proyecto: añade --si para confirmarlo")
                    if not _responde_si("¿Lo quito todo? [s/N] ", "quitar todo cambia archivos del proyecto: añade --si para confirmarlo"):
                        print("No he tocado nada.")
                        return 1
            res = qp.quitar(ruta, bool(getattr(a, "todo", False)))
            for h in res["hechos"]:
                print(f"  {h}")
            if res["respaldo"]:
                print(f"  copia de lo que habías modificado: {res['respaldo']}")
            for g in res["grupos_borrados"]:
                print(f"  grupo «{g}» borrado (se quedaba con un solo proyecto)")
            for g in res["grupos_actualizados"]:
                print(f"  sale del grupo «{g}»")
            # La última línea dice lo que pasó de verdad: una carpeta que nunca estuvo en la lista no se «quita» de ella.
            print(f"quitado de la lista: {r}" if estaba else f"limpiado (no estaba en la lista): {r}")
    elif a.accion == "buscar":
        hallados = proyectos.buscar(a.rutas[0] if a.rutas else ".")
        for p in hallados:
            print(f"{p['ruta']}" + (" (ya en la lista)" if p["registrado"] else ""))
        if not hallados:
            print(f"No encontré proyectos (repos git o carpetas con uxyngraphar) en {Path(a.rutas[0] if a.rutas else '.').resolve()}.")
    else:
        lista = proyectos.resumenes()
        for p in lista:
            marca = "NO EXISTE" if not p["existe"] else \
                f"{len(p['sistemas'])} sistemas" + (f", {p['actualizables']} por actualizar" if p["actualizables"] else "") + \
                (f", {p['alterados']} alterados" if p["alterados"] else "")
            print(f"{p['ruta']}\t{marca}")
        if not lista:
            print("No tienes proyectos en la lista. Añade uno con «uxyngraphar proyectos agregar RUTA» (o desde el panel).")
    return 0


def cmd_flujos_guardados(a) -> int:
    import flujos_guardados as guardados
    necesarios = {"guardar": "NOMBRE", "aplicar": "ID", "borrar": "ID", "exportar": "ID", "importar": "ARCHIVO",
                  "publicar": "ID", "traer": "EDITOR/FLUJO"}
    if a.accion in necesarios and not a.args:
        raise ValueError(f"flujos-guardados {a.accion}: falta {necesarios[a.accion]}")
    if a.accion == "guardar":
        print(guardados.desde_proyecto(Path(a.repo).resolve(), " ".join(a.args), a.descripcion))
    elif a.accion == "aplicar":
        codigo = 0
        for r in guardados.aplicar(a.args[0], a.args[1:] or [a.repo]):
            print(f"{r['ruta']}: " + (f"ERROR {r['error']}" if r["error"] else f"aplicado; instalados: {', '.join(r['instalados']) or '(ninguno)'}"))
            codigo = codigo or (1 if r["error"] else 0)
        return codigo
    elif a.accion == "borrar":
        guardados.borrar(a.args[0])
        print(f"borrado: {a.args[0]}")
    elif a.accion == "exportar":
        print(json.dumps(guardados.exportar(a.args[0]), ensure_ascii=False, indent=2))
    elif a.accion == "importar":
        print(guardados.importar(json.loads(Path(a.args[0]).read_text(encoding="utf-8"))))
    elif a.accion == "publicar":
        r = guardados.publicar(a.args[0], simular=a.simular)
        print(json.dumps(r, ensure_ascii=False, indent=2))
    elif a.accion == "traer":
        print(guardados.traer(a.args[0]))
    else:
        lista = guardados.listar()
        for g in lista:
            print(f"{g['id']}\t{g.get('nombre', '')}\t{g.get('flujo', {}).get('modo', '')}\t{', '.join(g.get('sistemas', []))}")
        if not lista:
            print("No tienes flujos guardados. Guarda el de un proyecto con «uxyngraphar flujos-guardados guardar NOMBRE --repo RUTA».")
    return 0


def cmd_accesos(a) -> int:
    import herramienta
    if a.quitar or a.tipos is not None:
        tipos = [] if a.quitar else (_lista(a.tipos) or [])
        if not a.quitar and not tipos:
            raise ValueError("indica qué accesos quieres (menu, escritorio, barra) o --quitar para retirarlos todos")
        r = herramienta.cambiar_accesos(tipos)
        print("\n".join(r["avisos"]) or "accesos directos actualizados")
    else:
        r = herramienta.accesos()
    for d in r["disponibles"]:
        print(f"{d['tipo']}\t{'creado' if d['creado'] else '-'}\t{d['etiqueta']}" + (f"  ({d['nota']})" if not d["posible"] else ""))
    return 0


def cmd_panel(a) -> int:
    import panel
    if a.cerrar:
        abierto = panel.cerrar_abierto()
        print(f"Panel cerrado (puerto {abierto['puerto']})." if abierto else "No hay ningún panel abierto.")
        return 0
    arrancar = panel.servir if a.primer_plano else panel.lanzar
    return arrancar(a.puerto, abrir=not a.no_abrir, bienvenida=a.bienvenida, mantener=a.mantener)


def cmd_mcp(a) -> int:
    import mcp_servidor
    return mcp_servidor.servir()


def cmd_conexiones(a) -> int:
    import conexiones
    import proyectos
    if a.accion == "ver":
        for c in conexiones.resumen(proyectos.listar()):
            marca = "en este equipo" if c["detectado"] else "no detectado"
            print(f"{c['id']:<9} {c['nombre']} ({marca}) · conectado en {len(c['proyectos'])} proyecto(s)")
        return 0
    if not a.agente or not a.proyectos:
        raise ValueError("indica el agente y al menos un proyecto")
    funcion = conexiones.conectar if a.accion == "conectar" else conexiones.desconectar
    for r in funcion(a.agente, a.proyectos):
        print(r if isinstance(r, str) else f"{r['proyecto']}: {r['instrucciones']}" + (f" · MCP en {r['mcp']}" if r["mcp"] else ""))
    return 0


def cmd_git(a) -> int:
    import git_ignorar
    raiz = Path(a.repo).resolve()
    if a.accion in ("ignorar", "subir"):
        r = git_ignorar.cambiar(raiz, a.accion == "ignorar", a.dejar_de_seguir)
        print(("Listo: " if r["cambiado"] else "Ya estaba así: ")
              + (f"git ignora {r['carpeta']}/ (bloque en {r['archivo']})" if r["ignorado"] else f"{r['carpeta']}/ se sube a git"))
        if r["dejados_de_seguir"]:
            print(f"{r['dejados_de_seguir']} archivo(s) dejan de seguirse en git (siguen en tu disco); haz commit para aplicarlo.")
    else:
        r = git_ignorar.estado(raiz)
        print(f"{r['carpeta']}/: " + ("git la ignora (no se sube)" if r["ignorado"] else "se sube a git"))
    if r["ignorado"] and r.get("seguidos"):
        print(f"Aviso: git ya seguía {r['seguidos']} archivo(s) de {r['carpeta']}/; para que dejen de subirse: "
              f"uxyngraphar git ignorar --dejar-de-seguir --repo {raiz}")
    if not r["git"]:
        print("(Esta carpeta aún no es un repositorio git: el ajuste se aplicará cuando lo sea.)")
    return 0


def _token_github() -> str | None:
    if os.environ.get("UXYNGRAPHAR_GITHUB_TOKEN"):
        return os.environ["UXYNGRAPHAR_GITHUB_TOKEN"]
    if sys.stdin.isatty():
        import getpass
        return getpass.getpass("Token de GitHub (Enter para conservar el guardado): ").strip() or None
    texto = sys.stdin.readline().strip()
    return texto or None


def _ayuda_token(rg, repo: str | None, destino: str) -> None:
    print("Crea el token en GitHub (ya lleva el nombre, la caducidad y el permiso «Contents: Read and write»):")
    print(f"  {rg.url_token(repo, destino)}")
    for paso in rg.PASOS_NUEVO_PAT[1:]:
        print(f"  {paso}")
    print(f"  {rg.AVISO_UN_REPOSITORIO}")


def cmd_respaldo(a) -> int:
    import respaldo_github as rg
    destino = a.sistema or rg.GENERAL
    nombre = "general" if destino == rg.GENERAL else f"de «{destino}»"
    if a.accion == "ver":
        c = rg.configuracion()
        filas = ([("general", c["general"], c["estado_general"])] if c["general"] else []) + [
            (f"sistema {pid}", cfg, cfg.get("estado")) for pid, cfg in c["sistemas"].items()]
        if not filas:
            print("Sin respaldo en GitHub. Configúralo: uxyngraphar respaldo configurar --repo https://github.com/tu-usuario/mis-sistemas")
        for titulo, cfg, estado in filas:
            est = estado or {}
            print(f"{titulo}: {cfg['repo']} · {rg.FRECUENCIAS[cfg['frecuencia']].lower()} · token …{cfg['token_final'] or '****'}")
            if est.get("resultado") == "error":
                print(f"  último intento con error ({est.get('intento')}): {est.get('error')}")
            elif est.get("ultimo_ok"):
                print(f"  último respaldo: {est['ultimo_ok']}" + (f" · {est['url']}" if est.get("url") else ""))
        return 0
    if a.accion == "token":
        _ayuda_token(rg, a.repo, destino)
        return 0
    if a.accion == "configurar":
        if not a.repo:
            raise ValueError("indica --repo https://github.com/tu-usuario/tu-repositorio")
        if not os.environ.get("UXYNGRAPHAR_GITHUB_TOKEN") and sys.stdin.isatty():
            _ayuda_token(rg, a.repo, destino)
        rg.guardar(destino, a.repo, _token_github(), a.frecuencia or "cambio", a.rama or "")
        print(f"Respaldo {nombre} guardado. Compruebo el acceso…")
        try:
            r = rg.probar(destino)
        except (rg.ErrorGitHub, ValueError) as e:
            print(f"Aviso: guardado, pero la conexión falla: {casa.mensaje_de_error(e)}", file=sys.stderr)
            return 1
        print(f"Conexión correcta con {r['repo']}: puede leer y escribir." + (f" {r['aviso']}" if r["aviso"] else ""))
        return 0
    if a.accion == "probar":
        r = rg.probar(destino)
        print(f"Conexión correcta con {r['repo']} (rama {r['rama']}): puede leer y escribir."
              + (f" {r['aviso']}" if r["aviso"] else ""))
        return 0
    if a.accion == "quitar":
        rg.quitar(destino)
        print(f"Respaldo {nombre} quitado." + (" El sistema vuelve a ir en el respaldo general." if a.sistema else ""))
        return 0
    if a.accion == "si-toca":
        for r in rg.si_toca():
            if not r["ok"]:
                print(f"respaldo {r['destino']}: {r['error']}", file=sys.stderr)
        return 0
    r = rg.respaldar(destino, "manual")
    print(f"Respaldo {nombre} hecho: {r['url']}" if r["commit"] else f"Respaldo {nombre}: sin cambios desde el último.")
    if r["omitidos"]:
        print(f"Omitidos por seguridad (parecen secretos o son demasiado grandes): {', '.join(r['omitidos'])}")
    return 0


def analizador() -> argparse.ArgumentParser:
    casa.ar.traducir_argparse()
    p = argparse.ArgumentParser(prog="uxyngraphar", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True, metavar="COMANDO", title="comandos")
    sub.add_parser("catalogo")
    sub.add_parser("sincronizar-comun")
    c = sub.add_parser("crear")
    c.add_argument("id")
    c.add_argument("--titulo", required=True)
    c.add_argument("--descripcion", default="")
    c.add_argument("--familia", required=True, choices=nomenclatura.NORMA["familias"])
    c.add_argument("--piezas", help=f"piezas estándar separadas por comas (por defecto: {','.join(catalogo.PIEZAS_AL_CREAR)})")
    c.add_argument("--json", action="store_true", help="ruta y pendientes en JSON")
    im = sub.add_parser("importar", help="sistema nuevo con el esqueleto completo a partir de un zip, archivos o una carpeta, sin perder nada")
    im.add_argument("origen", nargs="+", help="un .zip, una carpeta o uno o varios archivos")
    im.add_argument("--id", default="")
    im.add_argument("--titulo", default="")
    im.add_argument("--familia", default="", choices=["", *nomenclatura.NORMA["familias"]])
    im.add_argument("--modo", default="auto", choices=("auto", "crear", "adaptar"),
                    help="crear: sistema nuevo a partir de los archivos; adaptar: ya es un sistema, solo se añade o adapta el núcleo; auto: lo detecta")
    im.add_argument("--comprobar", action="store_true", help="solo muestra el resumen; no crea nada")
    im.add_argument("--json", action="store_true")
    g = sub.add_parser("generar")
    gs = g.add_subparsers(dest="accion", required=True)
    gp = gs.add_parser("plantilla")
    gp.add_argument("--id", default="contratos-de-pago")
    gp.add_argument("--familia", default="proceso", choices=nomenclatura.NORMA["familias"])
    gd = gs.add_parser("desde")
    gd.add_argument("spec", help="archivo JSON de especificación, o «-» para leerla de la entrada estándar")
    gd.add_argument("--aplicar", action="store_true")
    gd.add_argument("--json", action="store_true")
    gq = gs.add_parser("pendientes")
    gq.add_argument("id")
    gq.add_argument("--json", action="store_true")
    no = sub.add_parser("nomenclatura")
    no.add_argument("accion", nargs="?", choices=("migrar",))
    no.add_argument("--repo", default=".")
    no.add_argument("--aplicar", action="store_true")
    v = sub.add_parser("validar")
    v.add_argument("ids", nargs="*")
    v.add_argument("--completitud", action="store_true")
    v.add_argument("--implementado", action="store_true", help="además del formato, exige el contenido de un sistema implementado (no un esqueleto)")
    v.add_argument("--json", action="store_true")
    pz = sub.add_parser("pieza")
    pz.add_argument("id")
    pz.add_argument("accion", choices=("agregar", "quitar"))
    pz.add_argument("pieza", choices=list(esp.base.PIEZAS))
    ex = sub.add_parser("extension")
    ex.add_argument("id")
    ex.add_argument("accion", choices=("declarar",))
    ex.add_argument("carpeta")
    ex.add_argument("frase")
    ex.add_argument("--json", action="store_true")
    ip = sub.add_parser("indice-sistema")
    ip.add_argument("ids", nargs="*")
    ve = sub.add_parser("version", description="Sube la versión de un sistema del catálogo y añade su entrada al CHANGELOG.md. "
                                                "(Sin argumentos, «uxyngraphar version» dice la versión de la herramienta.)")
    ve.add_argument("id")
    ve.add_argument("nivel", choices=catalogo.NIVELES)
    ve.add_argument("--nota", default="", help="qué cambió (la línea del CHANGELOG.md; si no, queda una para completar)")
    sub.add_parser("mis-sistemas").add_argument("--json", action="store_true")
    el = sub.add_parser("eliminar")
    el.add_argument("ids", nargs="+")
    el.add_argument("--si", action="store_true", help="no preguntar (aunque esté instalado en proyectos)")
    pa = sub.add_parser("papelera")
    pa.add_argument("accion", nargs="?", choices=("ver", "vaciar"), default="ver")
    pa.add_argument("entrada", nargs="?", help="con «vaciar»: solo esa entrada (por defecto, toda la papelera)")
    pa.add_argument("--si", action="store_true", help="confirma que «vaciar» borra para siempre")
    pa.add_argument("--json", action="store_true")
    sub.add_parser("restaurar").add_argument("entrada", help="nombre de la entrada (uxyngraphar papelera) o id del sistema")
    du = sub.add_parser("duplicar")
    du.add_argument("id")
    du.add_argument("nuevo_id", metavar="nuevo-id")
    du.add_argument("--titulo", required=True)
    rn = sub.add_parser("renombrar")
    rn.add_argument("id")
    rn.add_argument("nuevo_id", metavar="nuevo-id", nargs="?")
    rn.add_argument("--titulo", required=True)
    sub.add_parser("archivar").add_argument("ids", nargs="+")
    sub.add_parser("desarchivar").add_argument("ids", nargs="+")
    co = sub.add_parser("construir")
    co.add_argument("ids", nargs="*")
    co.add_argument("--todos", action="store_true")
    co.add_argument("--destino", required=True)
    em = sub.add_parser("empaquetar")
    em.add_argument("ids", nargs="*")
    em.add_argument("--todos", action="store_true")
    em.add_argument("--destino", required=True)
    bu = sub.add_parser("buscar")
    bu.add_argument("texto", nargs="*")
    bu.add_argument("--familia", default="", choices=nomenclatura.NORMA["familias"])
    bu.add_argument("--json", action="store_true")
    inf = sub.add_parser("info")
    inf.add_argument("ref")
    inf.add_argument("--json", action="store_true")
    tr = sub.add_parser("traer")
    tr.add_argument("refs", nargs="+")
    pu = sub.add_parser("publicar")
    pu.add_argument("ids", nargs="*")
    pu.add_argument("--todos", action="store_true")
    pu.add_argument("--simular", action="store_true")
    se = sub.add_parser("sesion")
    se.add_argument("accion", nargs="?", default="ver", choices=("guardar", "borrar", "ver"))
    se.add_argument("token", nargs="?")
    se.add_argument("--json", action="store_true")
    ini = sub.add_parser("iniciar-sesion")
    ini.add_argument("--equipo", help="nombre con el que verás este equipo en «Equipos conectados»")
    ini.add_argument("--no-abrir", action="store_true", help="no abrir el navegador (muestra el enlace)")
    sub.add_parser("cerrar-sesion")
    si = sub.add_parser("sincronizar")
    si.add_argument("--json", action="store_true")
    ca = sub.add_parser("cache")
    ca.add_argument("accion", nargs="?", choices=("limpiar",))
    rp = sub.add_parser("reportar")
    rp.add_argument("ref", help="sistema: id, editor/id o editor/id@versión")
    rp.add_argument("--tipo", choices=("problema", "mejora", "duda"))
    rp.add_argument("--texto", help="qué pasó o qué falta («-» lo lee de la entrada estándar)")
    rp.add_argument("--mejora", metavar="PMS-…", help="envía una propuesta de mejora escrita por el agente en "
                    "uxyngraphar/trabajo/<id>/propuestas-de-mejora/ (implica --tipo mejora)")
    rp.add_argument("--repo", help="proyecto donde lo usas (para indicar la versión instalada)")
    rp.add_argument("--si", action="store_true", help="enviar sin preguntar (tras mostrar la vista previa)")
    rp.add_argument("--simular", action="store_true", help="solo la vista previa; no envía nada")
    rp.add_argument("--json", action="store_true")
    cr = sub.add_parser("creador")
    crs = cr.add_subparsers(dest="accion", required=True)
    crb = crs.add_parser("borradores")
    crb.add_argument("--json", action="store_true")
    for nombre in ("bajar", "subir"):
        x = crs.add_parser(nombre)
        x.add_argument("slug")
        x.add_argument("--conservar", choices=("web", "local"))
        x.add_argument("--json", action="store_true")
    crm = crs.add_parser("modelos")
    crm.add_argument("--json", action="store_true")
    crv = crs.add_parser("validar")
    crv.add_argument("--dir", required=True)
    crv.add_argument("--json", action="store_true")
    crn = crs.add_parser("nuevo")
    crn.add_argument("--dir", required=True)
    crn.add_argument("--id", required=True)
    crn.add_argument("--titulo", required=True)
    crn.add_argument("--familia", default="proceso", choices=nomenclatura.NORMA["familias"])
    crn.add_argument("--descripcion", default="")
    crn.add_argument("--json", action="store_true")
    crd = crs.add_parser("desde-spec")
    crd.add_argument("--dir", required=True)
    crd.add_argument("--json", action="store_true")
    cre = crs.add_parser("empaquetar")
    cre.add_argument("--dir", required=True)
    cre.add_argument("--destino", required=True)
    cre.add_argument("--json", action="store_true")
    an = sub.add_parser("andamiar")
    an.add_argument("id")
    an.add_argument("variante", nargs="?")
    an.add_argument("--nombre")
    an.add_argument("--repo", default=".")
    an.add_argument("--aplicar", action="store_true")
    pr = sub.add_parser("proyectos")
    pr.add_argument("accion", nargs="?", choices=("agregar", "quitar", "buscar"))
    pr.add_argument("rutas", nargs="*")
    pr.add_argument("--todo", action="store_true", help="con quitar: retira también todo lo que puso uxyngraphar en el proyecto")
    pr.add_argument("--si", action="store_true", help="con quitar --todo: no preguntar")
    fg = sub.add_parser("flujos-guardados")
    fg.add_argument("accion", nargs="?", choices=("guardar", "aplicar", "borrar", "exportar", "importar", "publicar", "traer"))
    fg.add_argument("--simular", action="store_true", help="con publicar: solo la vista previa")
    fg.add_argument("args", nargs="*")
    fg.add_argument("--repo", default=".")
    fg.add_argument("--descripcion", default="")
    ac = sub.add_parser("accesos")
    ac.add_argument("tipos", nargs="?")
    ac.add_argument("--quitar", action="store_true")
    gr = sub.add_parser("grupos")
    gr.add_argument("accion", nargs="?", choices=("guardar", "borrar", "actualizar", "verificar", "matriz", "aplicar-flujo"))
    gr.add_argument("args", nargs="*")
    gr.add_argument("--json", action="store_true")
    cp = sub.add_parser("completado")
    cp.add_argument("shell", choices=("bash", "zsh", "fish", "powershell"))
    dg = sub.add_parser("diagnostico")
    dg.add_argument("--json", action="store_true")
    dg.add_argument("--anonimizar", action="store_true", help="la carpeta personal pasa a ~ y los proyectos se nombran por su carpeta")
    dg.add_argument("--sin-red", action="store_true", help="no consultar la última versión publicada")
    it = sub.add_parser("integracion")
    it.add_argument("accion", nargs="?", choices=("agregar", "quitar"))
    it.add_argument("tipo", nargs="?", choices=("workflow", "precommit"))
    it.add_argument("--repo", default=".")
    for nombre in ("instalar", "actualizar", "quitar", "estado", "verificar", "indice", "flujo", "retirar", "deshacer"):
        s = sub.add_parser(nombre)
        s.add_argument("--repo", default=".")
        if nombre == "instalar":
            s.add_argument("ids", nargs="+")
            s.add_argument("--base", help="sistema base: FLUJO.json en trabajar_con con ese id")
        elif nombre == "actualizar":
            s.add_argument("ids", nargs="*")
            s.add_argument("--forzar", action="store_true")
        elif nombre == "quitar":
            s.add_argument("id")
            s.add_argument("--con-trabajo", action="store_true")
        elif nombre == "retirar":
            s.add_argument("--con-trabajo", action="store_true")
        elif nombre == "flujo":
            s.add_argument("--modo", choices=esp.MODOS)
            s.add_argument("--leer")
            s.add_argument("--trabajar-con")
            s.add_argument("--secuencia")
        elif nombre == "deshacer":
            s.add_argument("--lista", action="store_true", help="solo lista los cambios que se pueden deshacer")
            s.add_argument("--respaldo", help="nombre del respaldo (de --lista); por defecto, el último cambio")
        elif nombre == "verificar":
            s.add_argument("--segundos", type=float, default=repo.SEGUNDOS_VERIFICAR,
                           help=f"límite por verificación (por defecto {repo.SEGUNDOS_VERIFICAR}); si se agota, código 124")
            s.add_argument("--formato", choices=("texto", "json"), default="texto",
                           help="json: salida estable para CI (salida: 0 bien, 1 problemas, 2 error de ejecución)")
            s.add_argument("--trabajos", type=int, default=1, help="verificaciones a la vez (por defecto 1)")
    sub.add_parser("mcp", help="servidor MCP (stdio, solo lectura) para tus agentes; lo arrancan ellos")
    cx = sub.add_parser("conexiones", help="conectar tus agentes (Claude Code, Codex, Cursor…) con tus proyectos")
    cx.add_argument("accion", nargs="?", default="ver", choices=("ver", "conectar", "desconectar"),
                    help="por defecto, ver")
    cx.add_argument("agente", nargs="?")
    cx.add_argument("proyectos", nargs="*")
    gi = sub.add_parser("git", help="subir o no la carpeta de uxyngraphar a git en un proyecto")
    gi.add_argument("accion", nargs="?", default="ver", choices=("ver", "ignorar", "subir"), help="por defecto, ver")
    gi.add_argument("--repo", default=".")
    gi.add_argument("--dejar-de-seguir", action="store_true",
                    help="con «ignorar»: además saca del índice de git lo que ya seguía (no borra nada del disco)")
    rs = sub.add_parser("respaldo", help="respaldo en GitHub de tus sistemas de gobernanza y tus flujos")
    rs.add_argument("accion", nargs="?", default="ver", choices=("ver", "token", "configurar", "probar", "ahora", "quitar", "si-toca"),
                    help="por defecto, ver")
    rs.add_argument("--sistema", help="el respaldo propio de este sistema (sin él, el general)")
    rs.add_argument("--repo", help="URL del repositorio de GitHub")
    rs.add_argument("--frecuencia", choices=("cambio", "diaria", "semanal", "manual"))
    rs.add_argument("--rama", help="rama (por defecto, la principal del repositorio)")
    pa = sub.add_parser("panel")
    p.comandos = list(sub.choices)
    pa.add_argument("--puerto", type=int, default=0)
    pa.add_argument("--no-abrir", "--fondo", dest="no_abrir", action="store_true")
    pa.add_argument("--bienvenida", action="store_true", help=argparse.SUPPRESS)
    pa.add_argument("--mantener", action="store_true", help="no cerrarlo solo aunque no quede ninguna pestaña abierta")
    pa.add_argument("--primer-plano", action="store_true", help="atado a esta terminal (Ctrl+C lo cierra), con su registro a la vista")
    pa.add_argument("--cerrar", action="store_true", help="cierra el panel abierto en este equipo")
    return p


def cmd_servidor(a) -> int:
    import artefacto
    import remoto
    if a.cmd == "empaquetar":
        for pid in _ids_o_todos(a):
            z = artefacto.empaquetar(pid, Path(a.destino))
            print(f"{z}  sha256 {artefacto.sha256_de(z)}")
    elif a.cmd == "buscar":
        hallados = remoto.buscar(" ".join(a.texto), a.familia)
        if a.json:
            _json(hallados)
        for s in [] if a.json else hallados:
            ultima = (s.get("versiones") or [{}])[0].get("version", s.get("version", ""))
            print(f"{s.get('editor', '')}/{s['id']}  {ultima}  {s.get('titulo', '')}")
        if not hallados and not a.json:
            print("sin resultados")
    elif a.cmd == "info":
        f = remoto.ficha(a.ref)
        if a.json:
            _json(f)
        else:
            print(f"{f['editor']}/{f['id']} — {f.get('titulo', '')}\n{f.get('descripcion', '')}")
            for v in f.get("versiones", []):
                print(f"  {v['version']}  motor {v.get('motor', '')}" + ("  (retirada)" if v.get("retirada") else ""))
            print(f"para instalar: uxyngraphar instalar {f['id']}")
    elif a.cmd == "traer":
        for ref in a.refs:
            print(remoto.traer(ref))
    elif a.cmd == "publicar":
        import publicacion
        ids = [m["id"] for m in catalogo.listar() if not m["errores"]] if a.todos else a.ids
        if not ids:
            raise ValueError("indica ids o --todos")
        for pid in ids:
            r = publicacion.publicar_local(pid, simular=a.simular)
            if a.simular:
                print(f"{pid}: {r['id']}-{r['version']}.zip listo ({r['tamano']} bytes, sha256 {r['sha256']}); no se subió (--simular)")
                continue
            print(f"{pid}: publicado {r.get('editor', '')}/{r.get('id', pid)}@{r.get('version', '')}")
    elif a.cmd == "sesion":
        if a.accion == "guardar":
            if not a.token:
                raise ValueError("uso: uxyngraphar sesion guardar <token>")
            print(f"token guardado en {remoto.guardar_token(a.token)}")
        elif a.accion == "borrar":
            print("token borrado" if remoto.borrar_token() else "no había token guardado")
        else:
            return cmd_sesion_ver(a)
    elif a.cmd == "iniciar-sesion":
        return cmd_iniciar_sesion(a)
    elif a.cmd == "cerrar-sesion":
        r = remoto.cerrar_sesion()
        if r["borrada"]:
            print("sesión cerrada en este equipo" + ("" if r["revocada"] else " (sin red: revócala también en la web, «Equipos conectados»)"))
        else:
            print("no había sesión en este equipo")
    elif a.cmd == "sincronizar":
        return cmd_sincronizar(a)
    elif a.cmd == "cache":
        if a.accion == "limpiar":
            print(f"caché vaciada ({remoto.limpiar_cache()} versiones)")
        else:
            c = remoto.cache()
            for marca in sorted(c.glob(f"*/*/*/{remoto.MARCA_COMPLETO}")) if c.is_dir() else []:
                editor, pid, version = marca.parent.relative_to(c).parts
                print(f"{editor}/{pid}@{version}")
            print(f"carpeta: {c}")
    return 0


def cmd_sincronizar(a) -> int:
    import fuentes
    r = fuentes.sincronizar_biblioteca(None if a.json else lambda ref: print(f"traído: {ref}", flush=True))
    if a.json:
        _json(r)
        return 0 if not r["fallidos"] else 1
    print(f"Biblioteca: {r['total']} sistemas · {r['descargados']} traídos · {len(r['al_dia'])} ya estaban")
    for o in r["omitidos"]:
        print(f"  omitido {o['ref']}: {o['motivo']}")
    for f in r["fallidos"]:
        print(f"  error en {f['ref']}: {f['error']}", file=sys.stderr)
    if r["descargados"]:
        print("Las versiones nuevas no se aplican solas: «uxyngraphar estado» en cada repo y «uxyngraphar actualizar» cuando quieras.")
    return 0 if not r["fallidos"] else 1


def cmd_reportar(a) -> int:
    import reportes
    propuesta = None
    if a.mejora:
        if a.texto:
            print("error: usa --mejora o --texto, no ambos", file=sys.stderr)
            return 2
        _, propuesta = reportes.propuesta_instalada(a.ref, a.mejora, Path(a.repo) if a.repo else None)
        a.tipo, texto = "mejora", f"[{propuesta.id}] " + propuesta.cuerpo.strip()
    else:
        if not a.tipo or a.texto is None:
            print("error: indica --tipo y --texto (o --mejora PMS-…)", file=sys.stderr)
            return 2
        texto = sys.stdin.read() if a.texto == "-" else a.texto
    datos = reportes.armar(a.ref, a.tipo, texto, Path(a.repo) if a.repo else None)
    if a.json and (a.simular or not a.si):
        _json({"vista_previa": datos, "enviado": False})
        return 0
    if not a.json:
        print(reportes.vista_previa(datos))
    if a.simular:
        print("(--simular: no se envió nada)")
        return 0
    if not a.si:
        if not sys.stdin.isatty() or a.texto == "-":
            print("error: añade --si para enviarlo sin preguntar", file=sys.stderr)
            return 1
        if not _responde_si("¿Enviar esto al autor? [s/N] ", "añade --si para enviarlo sin preguntar"):
            print("no se envió nada")
            return 0
    r = reportes.enviar(datos)
    if propuesta is not None:
        __import__("uxyn_mejoras").marcar_enviada(propuesta)
    if a.json:
        _json({"vista_previa": datos, "enviado": True, **r})
    else:
        print("Ya lo habías enviado hoy; no se duplicó." if r["repetido"] else "Enviado. El autor lo verá en sus sugerencias. Gracias.")
    return 0


def cmd_iniciar_sesion(a) -> int:
    import remoto
    import webbrowser

    def avisar(datos: dict) -> None:
        print(f"Tu código: {datos['codigo_usuario']}")
        print(f"Apruébalo en: {datos['url_completa']}")
        abierto = False
        if not a.no_abrir:
            try:
                abierto = webbrowser.open(datos["url_completa"])
            except webbrowser.Error:
                abierto = False
        print("Se abrió el navegador; " if abierto else "Abre ese enlace en tu navegador; ", end="")
        print("comprueba que el código coincide y pulsa «Aprobar». Esperando…", flush=True)

    try:
        r = remoto.iniciar_sesion(a.equipo, avisar)
    except remoto.SesionRechazada as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\ncancelado", file=sys.stderr)
        return 130
    print(f"Listo: este equipo está conectado como @{r.get('usuario') or '?'}.")
    try:
        import fuentes
        hecho = fuentes.sincronizar_biblioteca()
        print(f"Biblioteca sincronizada: {hecho['descargados']} sistemas nuevos o actualizados.")
    except (remoto.SinServidor, PermissionError, OSError) as e:
        print(f"aviso: la biblioteca no se pudo sincronizar ahora ({e})", file=sys.stderr)
    return 0


def cmd_sesion_ver(a) -> int:
    import remoto
    datos = remoto.sesion()
    salida = {"servidor": remoto.servidor(), "tipo": "ninguna", "usuario": None}
    if os.environ.get("UXYNGRAPHAR_TOKEN"):
        salida["tipo"] = "variable UXYNGRAPHAR_TOKEN"
    elif datos:
        salida.update(tipo=datos.get("tipo"), usuario=datos.get("usuario"), equipo=datos.get("equipo"))
        if datos.get("tipo") == "sesion":
            try:
                yo = remoto.quien_soy()
                salida.update(usuario=yo.get("usuario"), email=yo.get("email"), equipo=yo.get("equipo"), valida=True)
            except PermissionError:
                salida["valida"] = False
            except remoto.SinServidor:
                salida["valida"] = None
    if a.json:
        _json(salida)
        return 0
    print(f"servidor: {salida['servidor'] or '(sin red)'}")
    if salida["tipo"] == "ninguna":
        print("sesión: ninguna  (conéctate con: uxyngraphar iniciar-sesion)")
    elif salida["tipo"] == "sesion":
        estado = {True: "activa", False: "caducada o revocada (vuelve a ejecutar «uxyngraphar iniciar-sesion»)",
                  None: "sin comprobar (sin red)"}[salida.get("valida")]
        print(f"sesión: @{salida.get('usuario') or '?'} en «{salida.get('equipo') or 'este equipo'}» — {estado}")
    else:
        print(f"sesión: token de automatización ({salida['tipo']})")
    return 0


CAMBIAN = {"instalar", "actualizar", "quitar", "retirar", "deshacer", "indice"}


def cmd_mis_sistemas(a) -> int:
    import mis_sistemas as ms
    if a.cmd == "mis-sistemas":
        if a.json:
            _json(ms.vista())
            return 0
        lineas = ms.arbol()
        print("\n".join(lineas) if lineas else f"Tu catálogo local está vacío ({catalogo.catalogo()}).")
        n = len(ms.papelera())
        if n:
            print(f"\nEn la papelera: {n} (uxyngraphar papelera)")
    elif a.cmd == "eliminar":
        for pid in a.ids:
            catalogo.carpeta(pid)   # todos existen antes de preguntar ni mover nada
        instalados = {pid: ms.instalado_en(pid) for pid in a.ids}
        instalados = {k: v for k, v in instalados.items() if v}
        for pid, donde in instalados.items():
            print(f"aviso: {pid} está instalado en {', '.join(donde)}; esos proyectos lo conservan (quítalo allí si quieres).")
        if instalados and not a.si:
            if not sys.stdin.isatty():
                raise ValueError("está instalado en proyectos: añade --si para eliminarlo igualmente del catálogo local")
            if not _responde_si("¿Lo mueves a la papelera igualmente? [s/N] ",
                                "está instalado en proyectos: añade --si para eliminarlo igualmente del catálogo local"):
                print("No he tocado nada.")
                return 1
        for h in ms.eliminar(a.ids):
            print(f"{h['id']}: en la papelera ({h['entrada']}). Para recuperarlo: uxyngraphar restaurar {h['id']}")
        print("Un borrador web o lo publicado en el servidor no se tocan.")
    elif a.cmd == "papelera" and a.accion == "vaciar":
        if not a.si:
            raise ValueError("vaciar la papelera borra para siempre: añade --si para confirmarlo")
        n = ms.vaciar(a.entrada)
        print(f"Borrado para siempre: {n} {'entrada' if n == 1 else 'entradas'} de la papelera.")
    elif a.cmd == "papelera":
        entradas = ms.papelera()
        if a.json:
            _json(entradas)
            return 0
        for e in entradas:
            print(f"{e['entrada']}  {e['id']} {e.get('version', '')}  {e.get('titulo', '')}  (eliminado {e.get('eliminado', '')[:16]})"
                  + ("  · ya hay otro sistema con ese id" if e["choca"] else ""))
        print("Restaurar: uxyngraphar restaurar <entrada|id> · vaciar: uxyngraphar papelera vaciar [ENTRADA] --si"
              if entradas else f"La papelera está vacía ({ms.carpeta_papelera()}).")
    elif a.cmd == "restaurar":
        r = ms.restaurar(ms.resolver_entrada(a.entrada))
        print(f"{r['id']}: de vuelta en el catálogo" + (f" (carpeta «{r['carpeta']}»)" if r.get("carpeta") else ""))
    elif a.cmd == "duplicar":
        r = ms.duplicar(a.id, a.nuevo_id, a.titulo)
        print(f"{r['id']}: copia de {a.id} con prefijos {', '.join(r['prefijos'].values()) or '(sin fichas)'}")
        if r["frases_quitadas"]:
            print(f"Frases de activación que no se copian porque chocarían con {a.id}: {', '.join(r['frases_quitadas'])}")
    elif a.cmd == "renombrar":
        r = ms.renombrar(a.id, a.titulo, a.nuevo_id)
        if not r["anterior"]:
            print(f"{a.id}: título cambiado a «{r['titulo']}»")
        else:
            print(f"{r['id']}: nombre nuevo de {a.id}; el anterior está en la papelera ({r['anterior']['entrada']}).")
            print("Los proyectos que tenían instalado el anterior lo conservan con su id hasta que instales el nuevo;"
                  " un borrador web o lo publicado siguen con el id anterior.")
    elif a.cmd in ("archivar", "desarchivar"):
        ms.archivar(a.ids, a.cmd == "archivar")
        for pid in a.ids:
            local = (catalogo.catalogo() / pid / esp.base.MANIFIESTO).is_file()
            if a.cmd == "desarchivar":
                print(f"{pid}: de vuelta en el Taller")
            elif local:
                print(f"{pid}: archivado: ya no sale en el Taller (sigue en tu catálogo y en tus proyectos)")
            else:
                print(f"{pid}: olvidado en el Taller de este equipo (no está en tu catálogo local; "
                      "un borrador web o lo publicado no se tocan)")
    return 0


def _ids_o_todos(a) -> list[str]:
    """Los ids pedidos o, con --todos, los del catálogo local; sin ninguno de los dos es un error (no un «hecho» vacío)."""
    if not a.todos and not a.ids:
        raise ValueError(f"{a.cmd}: indica los ids de los sistemas o --todos")
    ids = [m["id"] for m in catalogo.listar()] if a.todos else list(a.ids)
    if not ids:
        raise ValueError(f"{a.cmd} --todos: el catálogo local está vacío ({catalogo.catalogo()})")
    return ids


def _subanalizador(p: argparse.ArgumentParser, a: argparse.Namespace) -> tuple[argparse.ArgumentParser, list[str]]:
    """El analizador del (sub)comando que se pidió, p. ej. «creador modelos», y su ruta de nombres."""
    ruta: list[str] = []
    for dest in ("cmd", "accion"):
        subs = next((x for x in p._actions if isinstance(x, argparse._SubParsersAction)), None)  # noqa: SLF001
        nombre = getattr(a, dest, None)
        if subs is None or subs.dest != dest or nombre not in subs.choices:
            break
        p, ruta = subs.choices[nombre], [*ruta, nombre]
    return p, ruta


def _no_reconocidos(p: argparse.ArgumentParser, a: argparse.Namespace, sobrantes: list[str]) -> int:
    """Opciones de más: el error y el uso del subcomando (no la ayuda general de uxyngraphar)."""
    sp, ruta = _subanalizador(p, a)
    orden = " ".join(["uxyngraphar", *ruta])
    sp.print_usage(sys.stderr)
    tipo = "opción desconocida" if all(s.startswith("-") for s in sobrantes) else "opciones o argumentos no reconocidos"
    print(f"{orden}: error: {tipo}: {' '.join(sobrantes)}\nLas opciones de «{orden}»: {orden} --help", file=sys.stderr)
    return 2


def cmd_importar(a) -> int:
    import importar
    rutas = [Path(o).expanduser() for o in a.origen]
    if len(rutas) == 1 and rutas[0].is_dir():
        archivos = importar.desde_carpeta(rutas[0])
    elif len(rutas) == 1 and rutas[0].suffix.lower() == ".zip":
        archivos = importar.desde_zip(rutas[0].read_bytes())
    else:
        archivos = {r.name: r.read_bytes() for r in rutas}
    r = importar.importar(archivos, pid=a.id, titulo=a.titulo, familia=a.familia, aplicar=not a.comprobar,
                          nombre_origen=rutas[0].name, modo=a.modo)
    if a.json:
        _json(r)
        return 0
    print(f"{r['id']}: {'creado en ' + r['ruta'] if r['aplicado'] else 'vista previa (no se creó nada)'}")
    for clave, titulo in (("mapeados", "Colocados en su sitio"), ("fusionados", "Fusionados (tus valores mandan)"),
                          ("conservados", "Conservados tal cual")):
        if r[clave]:
            print(f"{titulo}:")
            for x in r[clave]:
                print(f"  {x['de']} → {x['a']}" + (f"  ({x['motivo']})" if x["motivo"] else ""))
    if r["de_la_base"]:
        print(f"Añadidos desde la base ({len(r['de_la_base'])}): {', '.join(r['de_la_base'])}")
    for x in r["renombrados"]:
        print(f"  renombrado: {x['de']} → {x['a']}")
    for x in r["ignorados"]:
        print(f"  ignorado (archivo de sistema): {x}")
    for x in r["avisos"]:
        print(f"  aviso: {x}")
    print(f"Modo: {'adaptar un sistema existente (solo el núcleo)' if r['modo'] == 'adaptar' else 'sistema nuevo a partir de tus archivos'}")
    print(f"Preservación: {r['preservacion']['resumen']}")
    if r["errores"]:
        print(f"Pendiente de completar ({len(r['errores'])}); «uxyngraphar generar pendientes {r['id']}» dice dónde.")
    imp = r.get("implementado")
    if imp:
        print("Implementado ✓" if imp["implementado"] else f"Aún no implementado ({len(imp['errores'])} pendiente(s)): «uxyngraphar validar {r['id']} --implementado»")
    return 0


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
              else "flujo" if a.cmd == "flujo" and (a.modo or a.leer or a.secuencia or a.trabajar_con)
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
                print("Nada pendiente: todos los sistemas del catálogo local siguen la nomenclatura actual.")
        elif a.cmd == "sincronizar-comun":
            cambiados = catalogo.sincronizar_comun()
            print(("scripts/comun al día en: " + ", ".join(cambiados)) if cambiados else "todas las copias de scripts/comun estaban al día")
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
            print("instalados: " + ", ".join(repo.instalar(Path(a.repo), a.ids, sistema_base=a.base))
                  + (f" · sistema base: {a.base}" if a.base else ""))
        elif a.cmd == "actualizar":
            hechos = repo.actualizar(Path(a.repo), a.ids or None, forzar=a.forzar)
            print("actualizados: " + (", ".join(hechos) or "(nada que actualizar)"))
            import vocabulario
            pendientes = vocabulario.pendientes(Path(a.repo).resolve())
            if pendientes:
                print(f"aviso: {pendientes} fichas usan status que los sistemas ya no tienen; para pasarlas al vocabulario nuevo:\n"
                      f"  uxyngraphar nomenclatura migrar --repo {Path(a.repo).resolve()}   (simula; añade --aplicar)")
        elif a.cmd == "quitar":
            repo.quitar(Path(a.repo), a.id, a.con_trabajo)
            print(f"quitado: {a.id}" + (" (con su trabajo)" if a.con_trabajo else " (su trabajo sigue en uxyngraphar/trabajo/)"))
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
                    print(f"No hay cambios que deshacer en {raiz}.")
                return 0
            r = transaccion.deshacer(raiz, a.respaldo)
            print(f"deshecho: {r['motivo']} ({r['fecha']}); para volver a como estaba: uxyngraphar deshacer --repo {raiz}")
        elif a.cmd == "retirar":
            import desinstalacion
            r = desinstalacion.retirar_de_proyecto(a.repo, a.con_trabajo)
            print("uxyngraphar quitado del proyecto")
            for h in r["hechos"]:
                print(f"  {h}")
            if not a.con_trabajo:
                print("El trabajo propio se conserva (uxyngraphar/trabajo/).")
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
