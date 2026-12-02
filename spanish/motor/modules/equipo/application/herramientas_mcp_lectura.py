"""Handlers MCP de lectura y consulta_nucleo."""

from __future__ import annotations

from pathlib import Path

import generar
import nucleo
import remoto

from .herramientas_mcp_nucleo import (
    MAX_BUSCAR, MAX_TEXTO, LECTURAS_NUCLEO, base, _carpeta_sistema, _exigir_integro, _ext_ok, _json, _proyecto,
    _resolver_pieza,
)
import especificacion as esp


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


