"""Catálogo de herramientas MCP de uxyngraphar (fuente única).

Capas: lectura · consulta_nucleo · escritura.
La escritura nunca es autónoma: exige UXYNGRAPHAR_HUMANO=1 o confirmado_por_persona + frase_confirmacion.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

import especificacion as esp
import generar
import nucleo
import remoto
import repo

base = esp.base
MAX_TEXTO = 60_000
MAX_BUSCAR = 30
LECTURAS_NUCLEO = (
    "readme.uxyn.md", "sistema.uxyn.md", "limites.uxyn.md", "permisos.uxyn.md", "memorias.uxyn.md",
)
EXTENSIONES_PIEZA = {".md", ".json", ".txt", ".uxyn.md"}
_ID_OK = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def _tool(name: str, description: str, capa: str, properties: dict | None = None,
          required: list[str] | None = None) -> dict:
    props = dict(properties or {})
    req = list(required or [])
    if capa == "escritura":
        props.setdefault("confirmado_por_persona", {
            "type": "boolean",
            "description": "true solo si la persona aprobó en este chat la frase_confirmacion",
        })
        props.setdefault("frase_confirmacion", {
            "type": "string",
            "description": "Debe coincidir con la frase del intento previo (p. ej. INSTALAR id)",
        })
    esquema: dict = {"type": "object", "properties": props}
    if req:
        esquema["required"] = req
    return {
        "name": name,
        "description": f"[{capa}] {description}",
        "inputSchema": esquema,
        "annotations": {"capa": capa},
        "_capa": capa,
    }


HERRAMIENTAS: list[dict] = [
    _tool("buscar_sistemas", "Busca sistemas en el catálogo remoto por el problema que resuelven.",
          "lectura",
          {"texto": {"type": "string", "description": "Qué problema quieres resolver"},
           "limite": {"type": "integer", "description": f"Máximo de resultados (1–{MAX_BUSCAR}, defecto 15)"}},
          ["texto"]),
    _tool("sistemas_del_proyecto",
          "Sistemas instalados en este proyecto: activación, familia, motor, integridad y recibo.",
          "lectura"),
    _tool("verificar_integridad",
          "Comprueba integridad y recibo externo. isError si hay alteración.",
          "consulta_nucleo",
          {"id": {"type": "string", "description": "Id del sistema; vacío = todos"}}),
    _tool("leer_sistema",
          "Lee piezas de un sistema instalado solo si está íntegro. Por defecto el núcleo; opcional piezas[].",
          "lectura",
          {"id": {"type": "string"},
           "piezas": {"type": "array", "items": {"type": "string"},
                      "description": "Rutas relativas (p. ej. readme.uxyn.md, skills/x/SKILL.md)"}},
          ["id"]),
    _tool("flujo",
          "Flujo activo (.uxyngraphar/flujo.uxyn.json) y presets del proyecto; aviso si cambió fuera del motor.",
          "lectura"),
    _tool("permisos_del_sistema",
          "Permisos del manifiesto y permisos.uxyn.md de un sistema íntegro.",
          "lectura", {"id": {"type": "string"}}, ["id"]),
    _tool("estado_proyecto",
          "Motor, integridad, flujo, protecciones y avisos compactos de este proyecto.",
          "consulta_nucleo"),
    _tool("alertas",
          "Alertas locales (integridad, flujo, protecciones). Por defecto solo no vistas.",
          "consulta_nucleo",
          {"limite": {"type": "integer", "description": "Máximo (1–100, defecto 30)"},
           "solo_no_vistas": {"type": "boolean", "description": "Por defecto true"}}),
    _tool("leer_indice", "Contenido de .uxyngraphar/indice.uxyn.md.", "lectura"),
    _tool("listar_piezas_sistema",
          "Árbol de archivos legibles de un sistema íntegro (md/json bajo el sistema).",
          "lectura", {"id": {"type": "string"}}, ["id"]),
    _tool("leer_pieza",
          "Lee un archivo relativo de un sistema íntegro (sin path escape; solo texto).",
          "lectura",
          {"id": {"type": "string"}, "ruta": {"type": "string", "description": "Ruta relativa dentro del sistema"}},
          ["id", "ruta"]),
    _tool("memorias_vigentes",
          "Memorias del proyecto (.uxyngraphar/trabajo/*/memorias/), solo lectura.",
          "lectura",
          {"id": {"type": "string", "description": "Filtrar por sistema; vacío = todos"}}),
    _tool("diagnostico",
          "Avisos del diagnóstico del motor para este proyecto (integridad, flujo, protecciones…).",
          "consulta_nucleo"),
    _tool("guia_mcp",
          "Guía corta: qué herramienta MCP usar y cuándo; reglas de escritura confirmada.",
          "lectura"),
    _tool("instalar_sistema",
          "Instala uno o más sistemas en el proyecto (desde caché/catálogo). Requiere confirmación.",
          "escritura",
          {"ids": {"type": "array", "items": {"type": "string"}, "description": "Ids a instalar"},
           "base": {"type": "string", "description": "Opcional: sistema base (trabajar_con)"}},
          ["ids"]),
    _tool("actualizar_sistema",
          "Actualiza sistemas instalados a la versión del catálogo/caché. Requiere confirmación.",
          "escritura",
          {"ids": {"type": "array", "items": {"type": "string"},
                   "description": "Ids; vacío = todos actualizables"},
           "forzar": {"type": "boolean", "description": "Reinstalar aunque la versión coincida"}}),
    _tool("quitar_sistema",
          "Quita un sistema instalado del proyecto. Destructivo. Requiere confirmación.",
          "escritura",
          {"id": {"type": "string"},
           "con_trabajo": {"type": "boolean", "description": "También borrar .uxyngraphar/trabajo/<id>"}},
          ["id"]),
    _tool("reparar_proyecto",
          "Repara sistemas del proyecto desde origen verificado (nunca reescribe hashes a mano).",
          "escritura"),
    _tool("cambiar_flujo",
          "Cambia campos seguros del flujo activo (modo, leer_por_defecto, secuencia, trabajar_con).",
          "escritura",
          {"modo": {"type": "string"},
           "leer_por_defecto": {"type": "array", "items": {"type": "string"}},
           "secuencia": {"type": "array", "items": {"type": "string"}},
           "trabajar_con": {"type": "string", "description": "Id o '-' para quitar"}}),
    _tool("regenerar_indice",
          "Regenera indice.uxyn.md, bloque de agentes y protecciones del proyecto.",
          "escritura"),
    _tool("marcar_alertas_vistas",
          "Marca las alertas locales como vistas (no repara la causa).",
          "escritura"),
]

_POR_NOMBRE = {t["name"]: t for t in HERRAMIENTAS}


def herramientas_para_list() -> list[dict]:
    """Esquema MCP tools/list (sin campos internos _capa)."""
    salida = []
    for t in HERRAMIENTAS:
        item = {k: v for k, v in t.items() if not k.startswith("_")}
        salida.append(item)
    return salida


def raiz_proyecto(desde: Path | None = None) -> Path | None:
    """La carpeta más cercana (hacia arriba) que tiene `.uxyngraphar/`."""
    actual = (desde or Path(os.environ.get("UXYNGRAPHAR_PROYECTO") or os.getcwd())).resolve()
    for carpeta in (actual, *actual.parents):
        if (carpeta / base.CARPETA_RAIZ).is_dir():
            return carpeta
    return None


def _proyecto() -> Path:
    raiz = raiz_proyecto()
    if not raiz:
        raise ValueError("Esta carpeta no tiene uxyngraphar: la persona puede instalar sistemas desde el panel o Conectar.")
    return raiz


def _json(datos) -> str:
    return json.dumps(datos, ensure_ascii=False, indent=1)


def _exigir_integro(raiz: Path, pid: str) -> dict:
    inf = nucleo.comprobar(raiz, pid, alertar=True)
    sis = (inf["sistemas"] or [{}])[0]
    if not sis.get("integro"):
        raise ValueError(nucleo.mensaje_sistema_alterado(pid))
    return sis


def _carpeta_sistema(raiz: Path, pid: str) -> Path:
    if not pid or not _ID_OK.match(pid):
        raise ValueError(f"Id de sistema no válido: «{pid}»")
    carpeta = raiz / base.CARPETA_SISTEMAS_DE_GOBERNANZA / pid
    if not (carpeta / base.MANIFIESTO).is_file():
        raise ValueError(f"No hay un sistema «{pid}» instalado en este proyecto.")
    return carpeta


def _humano_ok(argumentos: dict, frase_esperada: str) -> None:
    if os.environ.get(base.VARIABLE_HUMANO, "").strip() in ("1", "true", "sí", "si", "yes"):
        return
    if argumentos.get("confirmado_por_persona") is True and str(argumentos.get("frase_confirmacion") or "").strip() == frase_esperada:
        return
    raise ValueError(_json({
        "requiere_confirmacion": True,
        "frase": frase_esperada,
        "efecto": "La persona debe aprobar esta frase en el chat; luego rellama con "
                  "confirmado_por_persona=true y frase_confirmacion igual a «frase». "
                  "También vale UXYNGRAPHAR_HUMANO=1 en el proceso del MCP.",
        "como": {"confirmado_por_persona": True, "frase_confirmacion": frase_esperada},
    }))


def _ext_ok(ruta: Path) -> bool:
    nombre = ruta.name.lower()
    if nombre.endswith(".uxyn.md") or nombre.endswith(".uxyn.json"):
        return True
    return ruta.suffix.lower() in {".md", ".json", ".txt"}


def _resolver_pieza(carpeta: Path, rel: str) -> Path:
    rel = str(rel or "").replace("\\", "/").strip().lstrip("/")
    if not rel or ".." in rel.split("/") or rel.startswith(".") or "/." in f"/{rel}":
        raise ValueError(f"Ruta de pieza no permitida: «{rel}»")
    destino = (carpeta / rel).resolve()
    try:
        destino.relative_to(carpeta.resolve())
    except ValueError:
        raise ValueError(f"Ruta fuera del sistema: «{rel}»") from None
    if not destino.is_file():
        raise ValueError(f"No existe el archivo «{rel}» en el sistema.")
    if not _ext_ok(destino):
        raise ValueError(f"Tipo de archivo no legible por MCP: «{rel}»")
    return destino


# ---------- handlers lectura / núcleo ----------

def _buscar_sistemas(argumentos: dict) -> str:
    texto = str(argumentos.get("texto") or "")[:200]
    if not texto.strip():
        raise ValueError("Indica «texto» con el problema a buscar.")
    try:
        limite = int(argumentos.get("limite") or 15)
    except (TypeError, ValueError):
        limite = 15
    limite = max(1, min(MAX_BUSCAR, limite))
    encontrados = remoto.buscar(texto)[:limite]
    campos = ("editor", "id", "titulo", "descripcion", "familia", "version", "motor")
    return _json([{k: s.get(k) for k in campos if k in s or k in ("editor", "id", "titulo", "descripcion", "familia", "version")}
                  for s in encontrados])


def _sistemas_del_proyecto(_argumentos: dict) -> str:
    raiz = _proyecto()
    nucleo.asegurar_recibos(raiz, origen="mcp")
    inf = nucleo.comprobar(raiz, alertar=False)
    por_id = {s["id"]: s for s in inf["sistemas"]}
    filas = []
    for m in generar.instalados(raiz):
        n = por_id.get(m["id"]) or {}
        filas.append({
            "id": m.get("id"), "titulo": m.get("titulo"), "descripcion": m.get("descripcion"),
            "version": m.get("version"), "familia": m.get("familia"), "motor": m.get("motor"),
            "activacion": m.get("activacion"),
            "integro": bool(n.get("integro")), "sin_recibo": bool(n.get("sin_recibo")),
            "recibo_roto": bool(n.get("recibo_roto")),
        })
    return _json({"proyecto": str(raiz), "ok": inf.get("ok"), "sistemas": filas})


def _verificar_integridad(argumentos: dict) -> str:
    raiz = _proyecto()
    pid = str(argumentos.get("id") or "").strip() or None
    inf = nucleo.comprobar(raiz, pid, alertar=True)
    alterados = [s["id"] for s in inf.get("sistemas") or [] if not s.get("integro")]
    salida = {"ok": inf.get("ok"), "alterados": alterados, "informe": inf}
    texto = _json(salida)
    if pid:
        sis = (inf["sistemas"] or [{}])[0]
        if not sis.get("integro"):
            raise ValueError(nucleo.mensaje_sistema_alterado(pid) + "\n" + texto)
    elif not inf.get("ok"):
        raise ValueError("Sistemas alterados: " + ", ".join(alterados) + "\n" + texto)
    return texto


def _leer_sistema(argumentos: dict) -> str:
    raiz = _proyecto()
    pid = str(argumentos.get("id") or "")
    carpeta = _carpeta_sistema(raiz, pid)
    _exigir_integro(raiz, pid)
    piezas = argumentos.get("piezas")
    if isinstance(piezas, list) and piezas:
        partes = []
        for rel in piezas:
            ruta = _resolver_pieza(carpeta, str(rel))
            partes.append(f"=== {rel} ===\n{ruta.read_text(encoding='utf-8')}")
        return "\n\n".join(partes)[:MAX_TEXTO]
    partes = [f"=== {n} ===\n{(carpeta / n).read_text(encoding='utf-8')}"
              for n in LECTURAS_NUCLEO if (carpeta / n).is_file()]
    return "\n\n".join(partes)[:MAX_TEXTO]


def _flujo(_argumentos: dict) -> str:
    raiz = _proyecto()
    datos = generar.leer_flujo(raiz)
    presets = [{"id": p["id"], "nombre": p.get("nombre"), "activo": p.get("activo"),
                "modo": (p.get("flujo") or {}).get("modo")} for p in generar.listar_flujos_proyecto(raiz)]
    cuerpo = {"flujo": datos, "presets": presets}
    if base.flujo_cambiado_fuera(raiz):
        cuerpo["aviso"] = ("flujo.uxyn.json cambió fuera del panel y de uxyngraphar flujo. "
                           "Si no fue la persona, detente y pregúntale. Para cambiarlo usa cambiar_flujo "
                           "tras confirmación humana.")
    return _json(cuerpo)


def _permisos_del_sistema(argumentos: dict) -> str:
    raiz = _proyecto()
    pid = str(argumentos.get("id") or "")
    carpeta = _carpeta_sistema(raiz, pid)
    _exigir_integro(raiz, pid)
    m = base.leer_manifiesto(carpeta)
    md = (carpeta / "permisos.uxyn.md").read_text(encoding="utf-8") if (carpeta / "permisos.uxyn.md").is_file() else ""
    return _json({"id": pid, "manifiesto_permisos": m.get("permisos"), "permisos_md": md[:MAX_TEXTO]})


def _estado_proyecto(_argumentos: dict) -> str:
    import diagnostico
    raiz = _proyecto()
    nucleo.asegurar_recibos(raiz, origen="mcp")
    inf = nucleo.comprobar(raiz, alertar=False)
    avisos = [a for a in diagnostico.avisos(red=False)
              if not a.get("ruta") or Path(a["ruta"]).resolve() == raiz]
    return _json({
        "proyecto": str(raiz),
        "motor": esp.VERSION_MOTOR,
        "ok": inf.get("ok"),
        "sistemas": inf.get("sistemas"),
        "flujo_cambiado": inf.get("flujo_cambiado"),
        "protecciones": inf.get("protecciones"),
        "avisos": avisos,
    })


def _alertas(argumentos: dict) -> str:
    try:
        limite = int(argumentos.get("limite") or 30)
    except (TypeError, ValueError):
        limite = 30
    limite = max(1, min(100, limite))
    solo = argumentos.get("solo_no_vistas")
    if solo is None:
        solo = True
    filas = nucleo.alertas(limite=limite, solo_no_vistas=bool(solo))
    return _json({
        "alertas": filas,
        "accion": "Si hay integridad rota: reparar_proyecto tras confirmación humana; no reescribas archivos a mano.",
    })


def _leer_indice(_argumentos: dict) -> str:
    raiz = _proyecto()
    ruta = raiz / base.CARPETA_RAIZ / esp.INDICE
    if not ruta.is_file():
        generar.indice(raiz)
    return ruta.read_text(encoding="utf-8")[:MAX_TEXTO]


def _listar_piezas_sistema(argumentos: dict) -> str:
    raiz = _proyecto()
    pid = str(argumentos.get("id") or "")
    carpeta = _carpeta_sistema(raiz, pid)
    _exigir_integro(raiz, pid)
    archivos = []
    for p in sorted(carpeta.rglob("*")):
        if not p.is_file() or not _ext_ok(p):
            continue
        rel = p.relative_to(carpeta).as_posix()
        if "__pycache__" in rel or rel.endswith(".pyc"):
            continue
        archivos.append(rel)
    return _json({"id": pid, "archivos": archivos})


def _leer_pieza(argumentos: dict) -> str:
    raiz = _proyecto()
    pid = str(argumentos.get("id") or "")
    carpeta = _carpeta_sistema(raiz, pid)
    _exigir_integro(raiz, pid)
    ruta = _resolver_pieza(carpeta, str(argumentos.get("ruta") or ""))
    return f"=== {ruta.relative_to(carpeta).as_posix()} ===\n{ruta.read_text(encoding='utf-8')}"[:MAX_TEXTO]


def _memorias_vigentes(argumentos: dict) -> str:
    import memorias_repo
    raiz = _proyecto()
    filas = memorias_repo.listar(raiz)
    pid = str(argumentos.get("id") or "").strip()
    if pid:
        filas = [f for f in filas if f.get("id") == pid]
    # Quitar contenido largo: dejar metadatos + recorte
    limpio = []
    for s in filas:
        mems = []
        for m in s.get("memorias") or []:
            mems.append({k: m.get(k) for k in ("id", "status", "titulo", "fecha", "valida_hasta", "caducada", "ruta")} |
                        {"contenido": (m.get("contenido") or "")[:4000]})
        limpio.append({"id": s["id"], "titulo": s.get("titulo"), "propuestas": s.get("propuestas"), "memorias": mems})
    return _json(limpio)[:MAX_TEXTO]


def _diagnostico(_argumentos: dict) -> str:
    import diagnostico
    raiz = _proyecto()
    avisos = [a for a in diagnostico.avisos(red=False)
              if not a.get("ruta") or Path(a["ruta"]).resolve() == raiz]
    return _json({"proyecto": str(raiz), "avisos": avisos})


def _guia_mcp(_argumentos: dict) -> str:
    return (
        "uxyngraphar MCP — guía rápida\n\n"
        "1) Arranque: estado_proyecto o diagnostico; si hay alterados → verificar_integridad y avisa; no edites a mano.\n"
        "2) Leer gobernanza: sistemas_del_proyecto → leer_sistema / leer_pieza / permisos_del_sistema / flujo / leer_indice.\n"
        "3) Memorias: memorias_vigentes (solo lectura); proponer memorias nuevas sigue siendo por scripts del sistema.\n"
        "4) Escritura (instalar_sistema, actualizar_sistema, quitar_sistema, reparar_proyecto, cambiar_flujo, "
        "regenerar_indice, marcar_alertas_vistas): NUNCA sin que la persona apruebe la frase_confirmacion "
        "(o UXYNGRAPHAR_HUMANO=1). Primera llamada sin confirmación → JSON con requiere_confirmacion.\n"
        "5) No uses tools de escritura para «arreglar» un sistema alterado reescribiendo archivos: reparar_proyecto.\n"
    )


# ---------- handlers escritura ----------

def _instalar_sistema(argumentos: dict) -> str:
    raiz = _proyecto()
    ids = [str(x).strip() for x in (argumentos.get("ids") or []) if str(x).strip()]
    if not ids:
        raise ValueError("Indica ids: lista de sistemas a instalar.")
    frase = "INSTALAR " + ",".join(ids)
    _humano_ok(argumentos, frase)
    base_id = str(argumentos.get("base") or "").strip() or None
    instalados = repo.instalar(raiz, ids, sistema_base=base_id)
    return _json({"instalados": instalados, "proyecto": str(raiz)})


def _actualizar_sistema(argumentos: dict) -> str:
    raiz = _proyecto()
    ids_raw = argumentos.get("ids")
    ids = [str(x).strip() for x in (ids_raw or []) if str(x).strip()] if isinstance(ids_raw, list) else None
    forzar = bool(argumentos.get("forzar"))
    frase = "ACTUALIZAR " + (",".join(ids) if ids else "TODOS") + (";FORZAR" if forzar else "")
    _humano_ok(argumentos, frase)
    hechos = repo.actualizar(raiz, ids, forzar=forzar)
    return _json({"actualizados": hechos, "proyecto": str(raiz)})


def _quitar_sistema(argumentos: dict) -> str:
    raiz = _proyecto()
    pid = str(argumentos.get("id") or "").strip()
    if not pid:
        raise ValueError("Indica id del sistema a quitar.")
    con_trabajo = bool(argumentos.get("con_trabajo"))
    frase = f"QUITAR {pid}" + (";TRABAJO" if con_trabajo else "")
    _humano_ok(argumentos, frase)
    repo.quitar(raiz, pid, con_trabajo=con_trabajo)
    return _json({"quitado": pid, "con_trabajo": con_trabajo, "proyecto": str(raiz)})


def _reparar_proyecto(argumentos: dict) -> str:
    raiz = _proyecto()
    _humano_ok(argumentos, "REPARAR")
    hechos = repo.reparar(raiz)
    return _json({"reparados": hechos, "proyecto": str(raiz)})


def _cambiar_flujo(argumentos: dict) -> str:
    raiz = _proyecto()
    generar.flujo_inicial(raiz)
    actual = generar.leer_flujo(raiz)
    cambios: dict = {}
    if argumentos.get("modo") is not None:
        cambios["modo"] = str(argumentos.get("modo") or "").strip()
    if argumentos.get("leer_por_defecto") is not None:
        cambios["leer_por_defecto"] = list(argumentos.get("leer_por_defecto") or [])
    if argumentos.get("secuencia") is not None:
        cambios["secuencia"] = list(argumentos.get("secuencia") or [])
    if "trabajar_con" in argumentos:
        tw = argumentos.get("trabajar_con")
        cambios["trabajar_con"] = None if tw in ("-", "", None) else str(tw)
    if not cambios:
        raise ValueError("Indica al menos un campo: modo, leer_por_defecto, secuencia o trabajar_con.")
    frase = "CAMBIAR_FLUJO " + ",".join(sorted(cambios))
    _humano_ok(argumentos, frase)
    nuevo = {**{k: v for k, v in actual.items() if k != "preset"}, **cambios}
    errores = generar.guardar_flujo(raiz, nuevo)
    if errores:
        raise ValueError("flujo.uxyn.json no cambió:\n  " + "\n  ".join(errores))
    return _json({"flujo": generar.leer_flujo(raiz), "proyecto": str(raiz)})


def _regenerar_indice(argumentos: dict) -> str:
    raiz = _proyecto()
    _humano_ok(argumentos, "REGENERAR_INDICE")
    generar.regenerar(raiz)
    return _json({"ok": True, "indice": str(raiz / base.CARPETA_RAIZ / esp.INDICE), "proyecto": str(raiz)})


def _marcar_alertas_vistas(argumentos: dict) -> str:
    _humano_ok(argumentos, "MARCAR_ALERTAS")
    nucleo.marcar_alertas_vistas()
    return _json({"ok": True, "mensaje": "Alertas marcadas como vistas."})


_HANDLERS = {
    "buscar_sistemas": _buscar_sistemas,
    "sistemas_del_proyecto": _sistemas_del_proyecto,
    "verificar_integridad": _verificar_integridad,
    "leer_sistema": _leer_sistema,
    "flujo": _flujo,
    "permisos_del_sistema": _permisos_del_sistema,
    "estado_proyecto": _estado_proyecto,
    "alertas": _alertas,
    "leer_indice": _leer_indice,
    "listar_piezas_sistema": _listar_piezas_sistema,
    "leer_pieza": _leer_pieza,
    "memorias_vigentes": _memorias_vigentes,
    "diagnostico": _diagnostico,
    "guia_mcp": _guia_mcp,
    "instalar_sistema": _instalar_sistema,
    "actualizar_sistema": _actualizar_sistema,
    "quitar_sistema": _quitar_sistema,
    "reparar_proyecto": _reparar_proyecto,
    "cambiar_flujo": _cambiar_flujo,
    "regenerar_indice": _regenerar_indice,
    "marcar_alertas_vistas": _marcar_alertas_vistas,
}


def llamar(nombre: str, argumentos: dict | None = None) -> str:
    """Despacha una herramienta por nombre. ValueError/OSError → isError en el transporte."""
    fn = _HANDLERS.get(nombre)
    if not fn:
        raise ValueError(f"Herramienta desconocida: {nombre}")
    return fn(argumentos or {})


PROMPTS_MCP = [
    {
        "name": "conectar_proyecto",
        "description": "Pasos para conectar el agente local a uxyngraphar (CLI + MCP).",
        "arguments": [
            {"name": "agente", "description": "cursor|claude|codex|gemini|opencode|copilot|grok", "required": True},
            {"name": "proyecto", "description": "Ruta absoluta del proyecto", "required": True},
        ],
    },
    {
        "name": "revisar_integridad",
        "description": "Protocolo para revisar integridad del proyecto con tools MCP.",
        "arguments": [],
    },
]


def texto_prompt(nombre: str, argumentos: dict | None = None) -> str:
    argumentos = argumentos or {}
    if nombre == "conectar_proyecto":
        import conexiones
        return conexiones.texto_conectar(
            str(argumentos.get("agente") or "cursor"),
            str(argumentos.get("proyecto") or ""),
        ).get("prompt") or ""
    if nombre == "revisar_integridad":
        return (
            "Revisa la gobernanza de este proyecto con uxyngraphar MCP:\n"
            "1) Llama estado_proyecto y diagnostico.\n"
            "2) Si hay alterados, verificar_integridad y avisa a la persona.\n"
            "3) No edites sistemas a mano; si hay que restaurar, reparar_proyecto tras su confirmación.\n"
            "4) Lee flujo y leer_indice antes de tocar código.\n"
        )
    raise ValueError(f"Prompt desconocido: {nombre}")
