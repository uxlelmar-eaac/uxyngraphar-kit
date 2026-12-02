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

from .cli_comandos import _json, _lista  # noqa: E402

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

from .cli_equipo import _ids_o_todos  # noqa: E402


