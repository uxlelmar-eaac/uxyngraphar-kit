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
    accion = getattr(a, "accion_flujo", None) or None
    if accion == "listar-presets":
        presets = generar.listar_flujos_proyecto(raiz)
        if not presets:
            print("(sin presets de flujo en este proyecto; guarda uno con «uxyngraphar flujo guardar-como NOMBRE»)")
            return 0
        for p in presets:
            marca = "*" if p.get("activo") else "-"
            print(f"{marca}\t{p['id']}\t{p.get('nombre', '')}\t{p.get('flujo', {}).get('modo', '')}")
        return 0
    if accion == "guardar-como":
        if not a.nombre_o_id:
            raise ValueError("flujo guardar-como NOMBRE")
        fid = generar.guardar_flujo_proyecto(raiz, a.nombre_o_id, getattr(a, "descripcion", "") or "")
        print(fid)
        return 0
    if accion == "activar":
        if not a.nombre_o_id:
            raise ValueError("flujo activar ID")
        flujo = generar.activar_flujo_proyecto(raiz, a.nombre_o_id)
        print(json.dumps(flujo, ensure_ascii=False, indent=2))
        return 0
    if accion == "borrar":
        if not a.nombre_o_id:
            raise ValueError("flujo borrar ID")
        generar.borrar_flujo_proyecto(raiz, a.nombre_o_id)
        print(f"preset borrado: {a.nombre_o_id}")
        return 0
    flujo = generar.leer_flujo(raiz)
    cambios = {"modo": a.modo, "leer_por_defecto": _lista(a.leer), "secuencia": _lista(a.secuencia)}
    if a.trabajar_con is not None:
        cambios["trabajar_con"] = None if a.trabajar_con == "-" else a.trabajar_con
    cambios = {k: v for k, v in cambios.items() if v is not None}
    if cambios:
        # Cambiar el activo a mano desvincula el preset (sigue en .uxyngraphar/flujos/).
        errores = generar.guardar_flujo(raiz, {**{k: v for k, v in flujo.items() if k != "preset"}, **cambios})
        if errores:
            print("flujo.uxyn.json no cambió:\n  " + "\n  ".join(errores), file=sys.stderr)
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
        if e.get("recibo_roto"):
            extra += " (recibo)"
        print(f"{e['id']}\t{e['version']}\t{marca}{extra}")
    # 1.7.1: salir ≠ 0 si hay sistemas alterados (criterio del núcleo inmutable).
    return 1 if any(not e["integro"] for e in filas) else 0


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


