"""Generador de sistemas del catálogo, para personas y para agentes de IA (método: GENERADOR.md y GUIA-PARA-AGENTES.md).

Dos modos sobre la misma base que `catalogo.crear`:
  - completo: `desde_spec` escribe el sistema entero a partir de una especificación JSON (`plantilla_spec` da una de
    partida). Se genera en una carpeta oculta del catálogo y solo pasa al catálogo si valida sin errores.
  - guiado: `catalogo.crear` deja el esqueleto con marcadores {{…}} y `pendientes` dice qué falta, dónde y qué hacer después.

Todas las funciones devuelven datos (listas y diccionarios); la CLI y el panel deciden cómo mostrarlos.
"""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

import catalogo
import entrada
import especificacion as esp
import nomenclatura
import piezas

base = esp.base
FORMATO_SPEC = 1
OCULTA = ".generando-"
TEXTOS_OBLIGATORIOS = ("id", "titulo", "descripcion", "familia", "resumen", "que_resuelve", "entradas", "salidas")
GENERADAS = ("proceso", "skills", "plantillas", "ejemplos", "cambios")
NUCLEO = base.NUCLEO
LIMITES_POR_DEFECTO = {
    "reglas": [f"Solo se escribe en `{base.CARPETA_TRABAJO}/<id>/` y en el código que el pedido pida."],
    "detenerse": ["El pedido cae fuera del alcance del sistema o pide una acción de «Solo una persona» (permisos.uxyn.md)."],
}
PERMISOS_VACIOS = {"rutas": {"protegidas": [], "fuera_de_ia": []}, "acciones": {"agente": [], "solo_persona": []}}
MEMORIAS_POR_DEFECTO = {
    "recordar": ["Acuerdos con la persona sobre cómo aplicar este sistema en el proyecto que no están escritos en otra parte.",
                 "Particularidades del proyecto que cambian la forma de trabajar del sistema (rutas, nombres, excepciones aceptadas)."],
    "no_recordar": ["Lo que ya vive en fichas, en el código o en otro sistema: se enlaza, no se copia.",
                    "Datos que caducan enseguida (estado de una tarea, ramas, fechas sueltas) y secretos o credenciales."],
}
SIN_MARCADORES = ("plantillas/",)   # las plantillas de fichas llevan {{id}}, {{status}}… a propósito

AYUDA = {
    "formato": f"versión del formato de especificación (hoy {FORMATO_SPEC})",
    "id": "2 a 5 palabras kebab-case; empieza por el objeto gobernado (NOMENCLATURA.md)",
    "titulo": "las palabras del id, en orden, con tildes y mayúscula inicial",
    "descripcion": "una frase (máx. 300 caracteres) para el catálogo",
    "familia": " | ".join(nomenclatura.NORMA["familias"]),
    "activacion": "frases extra para activarlo (el id y el id con espacios se añaden solos)",
    "resumen": "una o dos frases: qué garantiza el sistema (abre sistema.uxyn.md)",
    "que_resuelve": "el problema de fondo en lenguaje llano: qué sale mal sin el sistema",
    "problemas": "[{id: síntoma en kebab-case, descripcion}] — idealmente 1 a 5",
    "fuera_de_alcance": "[{tema, derivar_a: id de un sistema del catálogo o null}] — al menos uno",
    "cuando_usarlo / cuando_no_usarlo": "listas de situaciones concretas",
    "entradas / salidas": "qué necesita del proyecto o de la persona / qué deja",
    "complementarios": "[{id, motivo}] sistemas del catálogo que se combinan con este",
    "decide_la_persona": "lo que solo decide una persona (va al README)",
    "limites": "{reglas: [reglas duras y comprobables], detenerse: [cuándo parar y preguntar]} → limites.uxyn.md (núcleo; si falta, texto genérico)",
    "permisos": "{rutas: {protegidas, fuera_de_ia}, acciones: {agente, solo_persona}} → «permisos» del manifiesto y permisos.uxyn.md (núcleo)",
    "proceso": "[{fase, titulo?, condicion?, objetivo, entradas?, pasos, criterio_salida, resuelve, skills?}] en orden",
    "skills": "[{nombre, titulo?, descripcion, resuelve, cuando, pasos, resultado?}] una acción por skill",
    "fichas": "{tipo: {prefijo?, inicial, estados: {status: carpeta} o status_validos, solo_humano?, espera_humano?, secciones?}}",
    "ajustes": "valores por defecto que cada proyecto puede cambiar en su ajustes.json",
    "ejemplos": "[{nombre, titulo, pedido, recorrido, resultado}] casos resueltos",
    "memorias": "{recordar: [qué conviene memorizar del proyecto], no_recordar: [qué no]} → memorias.uxyn.md (núcleo; si falta, texto genérico)",
    "piezas_extra": f"piezas que se añaden con marcadores para completar a mano: {', '.join(p for p in base.PIEZAS if p not in GENERADAS)}",
}

def _resuelve(donde: str, valores, ids: set[str]) -> list[str]:
    if valores is None:
        return []
    if not _textos(valores):
        return [f"{donde}.resuelve: lista de ids de «problemas»"]
    return [f"{donde}.resuelve: cita «{v}», que no está en «problemas»" for v in valores if v not in ids]


def _prefijos_usados(sistemas: dict[str, tuple[Path, dict]]) -> dict[str, str]:
    return {d.get("prefijo"): f"{pid}.{tipo}" for pid, (_, m) in sistemas.items() for tipo, d in m.get("fichas", {}).items()}


def _vinetas(items) -> str:
    return "\n".join(f"- {x}" for x in items)


def _numeradas(items) -> str:
    return "\n".join(f"{i}. {x}" for i, x in enumerate(items, 1))


def _lista_fm(items) -> str:
    return "[" + ", ".join(items or []) + "]"


def _sistema_md(spec: dict) -> str:
    fuera = [f"{f['tema']}: " + (f"`{f['derivar_a']}`" if f.get("derivar_a") else "no lo cubre el kit") + "."
             for f in spec["fuera_de_alcance"]]
    partes = [f"# {spec['titulo']}", spec["resumen"],
              "## Qué resuelve", spec["que_resuelve"],
              "## Problemas que cubre", _vinetas(f"`{p['id']}`: {p['descripcion']}" for p in spec["problemas"]),
              "## Fuera de alcance", _vinetas(fuera),
              "## Cuándo usarlo", _vinetas(spec["cuando_usarlo"])]
    if spec.get("cuando_no_usarlo"):
        partes += ["## Cuándo no usarlo", _vinetas(spec["cuando_no_usarlo"])]
    partes += ["## Entradas y salidas", _vinetas([f"Entradas: {spec['entradas']}", f"Salidas: {spec['salidas']}"])]
    if spec.get("complementarios"):
        partes += ["## Sistemas complementarios", _vinetas(f"`{c['id']}`: {c['motivo']}" for c in spec["complementarios"])]
    return "\n\n".join(partes) + "\n"


def _memorias_md(spec: dict) -> str:
    memorias = spec.get("memorias") or MEMORIAS_POR_DEFECTO
    pid = spec["id"]
    return (f"# Memorias\n\nLo que el agente y la persona acuerdan recordar de este proyecto al trabajar con {spec['titulo'].lower()}.\n\n"
            f"Viven en `{base.CARPETA_TRABAJO}/{pid}/memorias/` y se gestionan con "
            f"`python3 {base.CARPETA_SISTEMAS_DE_GOBERNANZA}/{pid}/scripts/uxyn/memorias.py`. El agente las lee al activar el "
            "sistema, aplica las vigentes y propone nuevas (quedan «propuesta»); solo una persona las aprueba o archiva (`--humano`).\n\n"
            f"## Qué recordar\n\n{_vinetas(memorias['recordar'])}\n\n## Qué no recordar\n\n{_vinetas(memorias['no_recordar'])}\n")


def _readme(spec: dict) -> str:
    texto = f"# {spec['titulo']}\n\n{entrada.INICIO}\n{entrada.FIN}\n"
    if spec.get("decide_la_persona"):
        texto += "\n## Lo que decide la persona\n\n" + _vinetas(spec["decide_la_persona"]) + "\n"
    return texto


def _limites_md(spec: dict) -> str:
    limites = spec.get("limites") or LIMITES_POR_DEFECTO
    reglas = [r.replace("<id>", spec["id"]) for r in limites["reglas"]]
    return ("# Límites\n\nSe cumplen en todo el trabajo del sistema. Romper uno lo decide una persona.\n\n" + _numeradas(reglas)
            + "\n\n## Cuándo detenerse y preguntar\n\n" + _vinetas(limites["detenerse"]) + "\n")


def _permisos_md(spec: dict) -> str:
    import uxyn_permisos as permisos
    texto = (f"# Permisos\n\nQué hace el agente solo y qué decide una persona al trabajar con {spec['titulo'].lower()}. "
             "El bloque siguiente se genera a partir de «permisos» en `sistema.uxyn.json`; lo demás es del autor.\n\n"
             f"{permisos.INICIO}\n{permisos.FIN}\n")
    if spec.get("decide_la_persona"):
        texto += "\n## Por qué\n\n" + _vinetas(spec["decide_la_persona"]) + "\n"
    return texto


def _fase_md(f: dict) -> str:
    partes = [f"---\nfase: {f['fase']}\nresuelve: {_lista_fm(f.get('resuelve'))}\nskills: {_lista_fm(f.get('skills'))}\n---",
              f"# Fase: {f.get('titulo') or f['fase'].replace('-', ' ')}"]
    if _texto(f.get("condicion")):
        partes.append(f["condicion"])
    partes += ["## Objetivo", f["objetivo"]]
    if f.get("entradas"):
        partes += ["## Entradas", _vinetas(f["entradas"])]
    partes += ["## Pasos", _numeradas(f["pasos"]), "## Criterio de salida", _vinetas(f["criterio_salida"])]
    return "\n\n".join(partes) + "\n"


def _skill_md(s: dict) -> str:
    partes = [f"---\nname: {s['nombre']}\ndescription: {s['descripcion']}\nresuelve: {_lista_fm(s.get('resuelve'))}\n---",
              f"# {s.get('titulo') or s['nombre'].replace('-', ' ').capitalize()}",
              "## Cuándo usarla", _vinetas(s["cuando"])]
    if s.get("cuando_no"):
        partes += ["## Cuándo no usarla", _vinetas(s["cuando_no"])]
    if s.get("entradas"):
        partes += ["## Entradas", _vinetas(s["entradas"])]
    partes += ["## Pasos", _numeradas(s["pasos"])]
    if s.get("validacion"):
        partes += ["## Validación", _vinetas(s["validacion"])]
    if s.get("resultado"):
        partes += ["## Resultado", _vinetas(s["resultado"])]
    return "\n\n".join(partes) + "\n"


def _ficha_md(d: dict) -> str:
    semilla = (catalogo.SEMILLAS / "plantillas" / "plantillas" / "ficha.md").read_text(encoding="utf-8")
    secciones = d.get("secciones") or []
    if not secciones:
        return semilla
    return semilla.replace("…\n", "".join(f"## {s}\n\n…\n\n" for s in secciones).rstrip("\n") + "\n")


def _ejemplo_md(e: dict) -> str:
    return (f"# Caso: {e['titulo']}\n\n## Pedido\n\n{e['pedido']}\n\n## Recorrido\n\n{e['recorrido']}\n\n"
            f"## Resultado\n\n{e['resultado']}\n")


def _definicion_ficha(tipo: str, d: dict, prefijo: str, unico: bool) -> dict:
    salida = {"carpeta": d.get("carpeta", "." if unico else tipo), "prefijo": prefijo, "plantilla": f"plantillas/{tipo}.md", "inicial": d.get("inicial")}
    for clave in ("estados", "status_validos", "solo_humano", "espera_humano", "comandos", "variantes"):
        if clave in d:
            salida[clave] = d[clave]
    return salida


def _escribir(c: Path, spec: dict, usados: dict[str, str]) -> None:
    pid = spec["id"]
    escribir = lambda rel, texto: ((c / rel).parent.mkdir(parents=True, exist_ok=True), (c / rel).write_text(texto, encoding="utf-8"))  # noqa: E731
    m = base.leer_manifiesto(c)
    frases = [pid, pid.replace("-", " "), *(spec.get("activacion") or [])]
    m["activacion"] = list(dict.fromkeys(frases))
    m["descripcion"] = spec["descripcion"]
    m["alcance"] = {"problemas": [{"id": p["id"], "descripcion": p["descripcion"]} for p in spec["problemas"]],
                    "fuera_de_alcance": [{"tema": f["tema"], "derivar_a": f.get("derivar_a")} for f in spec["fuera_de_alcance"]]}
    m["piezas"] = sorted({*piezas_de(spec), *(["pruebas"] if (c / "pruebas").is_dir() else [])}, key=list(base.PIEZAS).index)
    if spec.get("ajustes"):
        m["ajustes"] = spec["ajustes"]
    m["permisos"] = json.loads(json.dumps(spec.get("permisos") or PERMISOS_VACIOS))
    escribir(base.LIMITES, _limites_md(spec))
    escribir(base.PERMISOS, _permisos_md(spec))
    if spec.get("proceso"):
        m["proceso"] = [f["fase"] for f in spec["proceso"]]
        for f in spec["proceso"]:
            escribir(f"proceso/{f['fase']}.md", _fase_md(f))
    for s in spec.get("skills") or []:
        escribir(f"skills/{s['nombre']}/SKILL.md", _skill_md(s))
    if spec.get("fichas"):
        libres = dict(usados)
        m["fichas"] = {}
        for tipo, d in spec["fichas"].items():
            prefijo = d.get("prefijo") or nomenclatura.proponer_prefijo(pid if len(spec["fichas"]) == 1 else f"{tipo}-{pid}", set(libres))
            libres[prefijo] = f"{pid}.{tipo}"
            m["fichas"][tipo] = _definicion_ficha(tipo, d, prefijo, len(spec["fichas"]) == 1)
            escribir(f"plantillas/{tipo}.md", _ficha_md(d))
    for e in spec.get("ejemplos") or []:
        escribir(f"ejemplos/{e['nombre']}.md", _ejemplo_md(e))
    escribir("CHANGELOG.md", f"# Cambios\n\n## {m['version']}\n\n- Primera versión, generada desde una especificación.\n")
    escribir(base.DESCRIPCION, _sistema_md(spec))
    escribir(base.MEMORIAS, _memorias_md(spec))
    escribir(base.ENTRADA, _readme(spec))
    (c / base.MANIFIESTO).write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    entrada.actualizar(c)


def _errores_finales(c: Path, raiz: Path | None) -> list[str]:
    sistemas = catalogo._sistemas(raiz)
    sistemas[c.name] = (c, base.leer_manifiesto(c))
    nombres = nomenclatura.revisar_catalogo(sistemas)[c.name][0]
    return esp.validar_sistema(c) + [f"nomenclatura: {e}" for e in nombres]


def desde_spec(spec: dict, aplicar: bool = False, raiz: Path | None = None) -> dict:
    """Genera el sistema completo. Sin `aplicar` solo simula; con `aplicar` lo deja en el catálogo si valida sin errores.

    Devuelve {"id", "ruta", "aplicado", "archivos", "errores", "avisos"}. Nunca deja un sistema a medias en el catálogo.
    """
    r = validar_spec(spec, raiz)
    pid = spec.get("id") if isinstance(spec, dict) else None
    salida = {"id": pid, "ruta": None, "aplicado": False, "archivos": [], **r}
    if r["errores"]:
        return salida
    destino = catalogo.catalogo(raiz) / pid
    catalogo.catalogo(raiz).mkdir(parents=True, exist_ok=True)
    temporal = Path(tempfile.mkdtemp(prefix=OCULTA, dir=catalogo.catalogo(raiz)))
    try:
        extra = [p for p in piezas_de(spec) if p not in GENERADAS and p != "pruebas"] + ["pruebas", "cambios"]   # pruebas de serie (M-07)
        c = catalogo.crear(pid, spec["titulo"], spec["descripcion"], raiz=temporal, familia=spec["familia"], piezas=extra)
        _escribir(c, spec, _prefijos_usados(catalogo._sistemas(raiz)))
        salida["errores"] = _errores_finales(c, raiz)
        salida["avisos"] = r["avisos"] + esp.avisos_sistema(c)
        salida["archivos"] = base.archivos_del_sistema(c)
        if aplicar and not salida["errores"]:
            if destino.exists():
                raise FileExistsError(f"ya existe {destino}")
            c.rename(destino)
            salida.update(ruta=str(destino), aplicado=True)
    finally:
        shutil.rmtree(temporal, ignore_errors=True)
    return salida


def marcadores(c: Path) -> list[dict]:
    """Marcadores {{…}} por rellenar, con archivo y línea (las plantillas de fichas los llevan a propósito)."""
    salida = []
    # El orden del sistema de archivos cambia entre Windows y Linux; «siguiente» debe ser el mismo en todos.
    for rel in sorted(base.archivos_del_sistema(c), key=lambda r: (r not in NUCLEO, r != base.DESCRIPCION, r)):
        if not rel.endswith((".md", ".json")) or rel.startswith(SIN_MARCADORES):
            continue
        for n, linea in enumerate((c / rel).read_text(encoding="utf-8").splitlines(), 1):
            for marca in piezas.MARCADOR.findall(linea):
                salida.append({"archivo": rel, "linea": n, "marcador": marca, "texto": linea.strip()})
    return salida


def pendientes(pid: str, raiz: Path | None = None) -> dict:
    """Lo que le falta a un sistema del catálogo, por prioridad, y la siguiente acción concreta («siguiente»)."""
    c = catalogo.carpeta(pid, raiz)
    m = base.leer_manifiesto(c)
    errores = _errores_finales(c, raiz)
    marcas = marcadores(c)
    completitud = piezas.completitud(c, m)
    avisos = [a for a in esp.avisos_sistema(c) if "marcadores sin rellenar" not in a]
    reales = [e for e in errores if "marcadores sin rellenar" not in e]
    en_nucleo = [x for x in marcas if x["archivo"] in NUCLEO]
    if en_nucleo:
        x = en_nucleo[0]
        siguiente = f"Rellena {x['marcador']} en {x['archivo']}:{x['linea']} (el núcleo no valida con marcadores)"
    elif reales:
        siguiente = f"Corrige: {reales[0]}"
    elif marcas:
        x = marcas[0]
        siguiente = f"Rellena {x['marcador']} en {x['archivo']}:{x['linea']}"
    elif completitud["faltan_recomendadas"]:
        p = completitud["faltan_recomendadas"][0]
        siguiente = f"Valora la pieza recomendada «{p}»: uxyngraphar pieza {pid} agregar {p}"
    elif avisos:
        siguiente = f"Revisa el aviso: {avisos[0]}"
    else:
        siguiente = (f"Listo: anota el cambio en CHANGELOG.md, sube la versión si procede (uxyngraphar version {pid} …) "
                     f"y ejecuta las pruebas del sistema")
    return {"id": pid, "listo": not errores and not marcas, "errores": errores, "marcadores": marcas,
            "faltan_recomendadas": completitud["faltan_recomendadas"], "avisos": avisos, "siguiente": siguiente}

from .generator import piezas_de, validar_spec, _texto, _textos  # noqa: E402

