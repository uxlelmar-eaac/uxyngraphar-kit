"""Comandos de la CLI uxyngraphar (extraídos de cli.py)."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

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

from .cli_comandos import _lista, _json, _responde_si, _repo_inexistente, _implementado, _imprimir_pendientes  # noqa: E402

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


