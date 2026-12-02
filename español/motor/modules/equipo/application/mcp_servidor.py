"""uxyngraphar como servidor MCP (stdio) para tus agentes: Claude Code, Codex, Cursor, Gemini CLI, OpenCode, Copilot…

Solo lectura + consulta de núcleo: buscar sistemas, ver los del proyecto, leer uno (tras verificar integridad),
flujo, permisos, estado y alertas. Instalar, quitar o cambiar el flujo lo decide la persona desde el panel
(regla 4 del bloque de AGENTES.md). Se arranca con `uxyngraphar mcp` desde la carpeta del proyecto.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import especificacion as esp
import generar
import nucleo
import remoto

base = esp.base
PROTOCOLO = "2025-06-18"
MAX_TEXTO = 60_000
LECTURAS = ("readme.uxyn.md", "sistema.uxyn.md", "limites.uxyn.md", "permisos.uxyn.md", "memorias.uxyn.md")

HERRAMIENTAS = [
    {"name": "buscar_sistemas", "description": "Busca sistemas de gobernanza en el catálogo de uxyngraphar por el problema que resuelven.",
     "inputSchema": {"type": "object", "properties": {"texto": {"type": "string", "description": "Qué problema quieres resolver"}},
                     "required": ["texto"]}},
    {"name": "sistemas_del_proyecto", "description": "Sistemas de gobernanza instalados en este proyecto, con activación e integridad.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "verificar_integridad", "description": "Comprueba integridad y recibo externo de un sistema (o de todos). isError si hay alteración.",
     "inputSchema": {"type": "object", "properties": {"id": {"type": "string", "description": "Id del sistema; vacío = todos"}},
                     "required": []}},
    {"name": "leer_sistema", "description": "Lee un sistema instalado (README, alcance, límites, permisos, memorias) solo si está íntegro.",
     "inputSchema": {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}},
    {"name": "flujo", "description": "Cómo quiere trabajar la persona en este proyecto (.uxyngraphar/flujo.uxyn.json), con aviso si cambió fuera del motor.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "permisos_del_sistema", "description": "Resume permisos.uxyn.md y el campo permisos del manifiesto de un sistema íntegro.",
     "inputSchema": {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}},
    {"name": "estado_proyecto", "description": "Versión del motor, integridad de sistemas, flujo y protecciones de este proyecto.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "alertas", "description": "Alertas locales no vistas (integridad, flujo, protecciones).",
     "inputSchema": {"type": "object", "properties": {}}},
]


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
        raise ValueError("Esta carpeta no tiene uxyngraphar: la persona puede instalar sistemas desde el panel.")
    return raiz


def _exigir_integro(raiz: Path, pid: str) -> dict:
    inf = nucleo.comprobar(raiz, pid, alertar=True)
    sis = (inf["sistemas"] or [{}])[0]
    if not sis.get("integro"):
        raise ValueError(nucleo.mensaje_sistema_alterado(pid))
    return sis


def llamar(nombre: str, argumentos: dict) -> str:
    if nombre == "buscar_sistemas":
        texto = str(argumentos.get("texto") or "")[:200]
        encontrados = remoto.buscar(texto)[:15]
        return json.dumps([{k: s.get(k) for k in ("editor", "id", "titulo", "descripcion", "familia", "version")} for s in encontrados],
                          ensure_ascii=False, indent=1)
    if nombre == "sistemas_del_proyecto":
        raiz = _proyecto()
        nucleo.asegurar_recibos(raiz, origen="mcp")
        inf = nucleo.comprobar(raiz, alertar=False)
        por_id = {s["id"]: s for s in inf["sistemas"]}
        filas = []
        for m in generar.instalados(raiz):
            n = por_id.get(m["id"]) or {}
            filas.append({k: m.get(k) for k in ("id", "titulo", "descripcion", "version", "activacion")} |
                         {"integro": bool(n.get("integro")), "sin_recibo": bool(n.get("sin_recibo"))})
        return json.dumps(filas, ensure_ascii=False, indent=1)
    if nombre == "verificar_integridad":
        raiz = _proyecto()
        pid = str(argumentos.get("id") or "").strip() or None
        inf = nucleo.comprobar(raiz, pid, alertar=True)
        texto = json.dumps(inf, ensure_ascii=False, indent=1)
        if pid:
            sis = (inf["sistemas"] or [{}])[0]
            if not sis.get("integro"):
                raise ValueError(nucleo.mensaje_sistema_alterado(pid) + "\n" + texto)
        elif not inf.get("ok"):
            alterados = [s["id"] for s in inf["sistemas"] if not s.get("integro")]
            raise ValueError("Sistemas alterados: " + ", ".join(alterados) + "\n" + texto)
        return texto
    if nombre == "leer_sistema":
        raiz = _proyecto()
        pid = str(argumentos.get("id") or "")
        carpeta = raiz / base.CARPETA_SISTEMAS_DE_GOBERNANZA / pid
        if not pid or "/" in pid or "\\" in pid or pid.startswith(".") or not (carpeta / base.MANIFIESTO).is_file():
            raise ValueError(f"No hay un sistema «{pid}» instalado en este proyecto.")
        _exigir_integro(raiz, pid)
        partes = [f"=== {n} ===\n{(carpeta / n).read_text(encoding='utf-8')}" for n in LECTURAS if (carpeta / n).is_file()]
        return "\n\n".join(partes)[:MAX_TEXTO]
    if nombre == "flujo":
        raiz = _proyecto()
        datos = generar.leer_flujo(raiz)
        if base.flujo_cambiado_fuera(raiz):
            return json.dumps({"flujo": datos, "aviso": "flujo.uxyn.json cambió fuera del panel y de uxyngraphar flujo. "
                               "Si no fue la persona, detente y pregúntale."}, ensure_ascii=False, indent=1)
        return json.dumps(datos, ensure_ascii=False, indent=1)
    if nombre == "permisos_del_sistema":
        raiz = _proyecto()
        pid = str(argumentos.get("id") or "")
        carpeta = raiz / base.CARPETA_SISTEMAS_DE_GOBERNANZA / pid
        if not pid or not (carpeta / base.MANIFIESTO).is_file():
            raise ValueError(f"No hay un sistema «{pid}» instalado en este proyecto.")
        _exigir_integro(raiz, pid)
        m = base.leer_manifiesto(carpeta)
        md = (carpeta / "permisos.uxyn.md").read_text(encoding="utf-8") if (carpeta / "permisos.uxyn.md").is_file() else ""
        return json.dumps({"id": pid, "permisos": m.get("permisos"), "permisos_md": md[:MAX_TEXTO]},
                          ensure_ascii=False, indent=1)
    if nombre == "estado_proyecto":
        raiz = _proyecto()
        nucleo.asegurar_recibos(raiz, origen="mcp")
        inf = nucleo.comprobar(raiz, alertar=False)
        return json.dumps({
            "proyecto": str(raiz),
            "motor": esp.VERSION_MOTOR,
            "ok": inf.get("ok"),
            "sistemas": inf.get("sistemas"),
            "flujo_cambiado": inf.get("flujo_cambiado"),
            "protecciones": inf.get("protecciones"),
        }, ensure_ascii=False, indent=1)
    if nombre == "alertas":
        return json.dumps(nucleo.alertas(limite=30, solo_no_vistas=True), ensure_ascii=False, indent=1)
    raise ValueError(f"Herramienta desconocida: {nombre}")


def responder(mensaje: dict) -> dict | None:
    """Una petición JSON-RPC → su respuesta (None para notificaciones)."""
    metodo, ident = mensaje.get("method"), mensaje.get("id")
    if ident is None:
        return None
    resultado: dict
    if metodo == "initialize":
        # Comprobación rápida del núcleo al arrancar (no tumba el MCP si falla).
        try:
            raiz = raiz_proyecto()
            if raiz:
                nucleo.asegurar_recibos(raiz, origen="mcp-init")
                nucleo.comprobar(raiz, alertar=True)
        except Exception as e:  # noqa: BLE001 — el MCP no debe tumbarse al arrancar
            sys.stderr.write(f"uxyngraphar mcp: aviso al comprobar el núcleo: {e}\n")
        resultado = {"protocolVersion": (mensaje.get("params") or {}).get("protocolVersion") or PROTOCOLO,
                     "capabilities": {"tools": {}},
                     "serverInfo": {"name": "uxyngraphar", "version": esp.VERSION_MOTOR}}
    elif metodo == "ping":
        resultado = {}
    elif metodo == "tools/list":
        resultado = {"tools": HERRAMIENTAS}
    elif metodo == "tools/call":
        params = mensaje.get("params") or {}
        try:
            texto = llamar(str(params.get("name")), params.get("arguments") or {})
            resultado = {"content": [{"type": "text", "text": texto}], "isError": False}
        except (ValueError, OSError, remoto.SinServidor, LookupError) as e:
            resultado = {"content": [{"type": "text", "text": str(e)}], "isError": True}
    else:
        return {"jsonrpc": "2.0", "id": ident, "error": {"code": -32601, "message": f"método no soportado: {metodo}"}}
    return {"jsonrpc": "2.0", "id": ident, "result": resultado}


def resumen_panel(proyectos: list | None = None) -> dict:
    """Datos para la sección MCP del panel: herramientas, comando manual y agentes con MCP."""
    import conexiones
    herramientas = []
    for t in HERRAMIENTAS:
        esquema = t.get("inputSchema") or {}
        herramientas.append({
            "nombre": t["name"],
            "descripcion": t["description"],
            "parametros": list((esquema.get("properties") or {}).keys()),
            "requeridos": list(esquema.get("required") or []),
        })
    return {
        "protocolo": PROTOCOLO,
        "comando": "uxyngraphar mcp",
        "solo_lectura": True,
        "herramientas": herramientas,
        "mcp_manual": conexiones.mcp_manual(),
        "agentes": conexiones.resumen(list(proyectos or [])),
    }


def servir(entrada=None, salida=None) -> int:
    entrada = entrada or sys.stdin
    salida = salida or sys.stdout
    for linea in entrada:
        if not linea.strip():
            continue
        respuesta: dict | None
        try:
            mensaje = json.loads(linea)
        except ValueError:
            respuesta = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "JSON no válido"}}
        else:
            respuesta = responder(mensaje) if isinstance(mensaje, dict) else None
        if respuesta is not None:
            salida.write(json.dumps(respuesta, ensure_ascii=False) + "\n")
            salida.flush()
    return 0
