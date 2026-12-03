"""Archivos generados por el motor en un repo: .uxyngraphar/indice.uxyn.md, bloque de AGENTES.md/AGENTS.md/CLAUDE.md y flujo.uxyn.json
inicial. El bloque es el mismo y completo en los tres archivos: cada agente lee solo el suyo (Claude Code, CLAUDE.md;
Codex y otros, AGENTS.md) y no se puede confiar en que siga un puntero a otro archivo."""

from __future__ import annotations

import json
import re
import time
import unicodedata
from pathlib import Path

import especificacion as esp
import protecciones

base = esp.base
INICIO = "<!-- uxyngraphar:inicio -->"
FIN = "<!-- uxyngraphar:fin -->"
ARCHIVOS_AGENTE = ("AGENTES.md", "AGENTS.md", "CLAUDE.md")
# Archivos de otros agentes que se mantienen con el bloque solo si el proyecto ya los tiene (M-15).
OPCIONALES = (".github/copilot-instructions.md", "GEMINI.md")
_R = base.CARPETA_RAIZ
_S = base.CARPETA_SISTEMAS_DE_GOBERNANZA
_T = base.CARPETA_TRABAJO
CARPETA_FLUJOS_PROYECTO = f"{_R}/flujos"
_ID_PRESET = re.compile(r"^[a-z0-9][a-z0-9-]*$")
FORMATO_PRESET = 1

BLOQUE = f"""{INICIO}
## uxyngraphar — sistemas de gobernanza

Este proyecto tiene gobernanza en `{_R}/` (índice: `{_R}/indice.uxyn.md`). **Antes de editar código del proyecto**, pasa por este protocolo. Rutas relativas a la carpeta de este archivo.

1. **Entrada obligatoria (cada pedido):** lee `{_R}/indice.uxyn.md`, `{_R}/flujo.uxyn.json` y, si existe, lista `{_R}/flujos/` (presets del proyecto). No empieces a desarrollar hasta saber qué sistemas aplican.
2. **Qué aplicar (prioridad):**
   - Si el pedido nombra un sistema o protocolo («usa el sistema de gobernanza <frase>», «usa el sistema <frase>», «sigue el protocolo <frase>»; frases en `indice.uxyn.md`), **activa esos** aunque el flujo diga otra cosa.
   - Si no nombra ninguno, sigue el modo de `flujo.uxyn.json`:
     - `trabajar_con`: ese es el sistema base: aplícalo en **cada** pedido aunque no lo nombre; si el pedido nombra otros, aplícalos también.
     - `secuencia`: recorre esos sistemas en orden.
     - `leer_por_defecto`: lee el `readme.uxyn.md` de esos sistemas en cada pedido; aplica solo los nombrados (y pregunta si el pedido pide trabajo sin nombrar ninguno).
     - `manual`: **no inventes un sistema ni codifiques a ciegas.** Pregunta qué sistema o preset usar (recomienda con base en `indice.uxyn.md` y en `{_R}/flujos/`); solo continúa sin gobernanza si la persona lo autoriza de forma explícita en ese pedido.
   - Si hay varios presets en `{_R}/flujos/` y no está claro, o el pedido pide cambiar de flujo: lista, recomienda, pregunta activar / guardar el actual / quitar. **No escribas** `flujo.uxyn.json` ni `{_R}/flujos/` tú: indica el comando (`uxyngraphar flujo …`) o el panel; lo decide la persona.
3. **Al activar un sistema `<id>`:** ejecuta `python3 {_S}/<id>/scripts/uxyn/verificar-integridad.py`; si falla, detente y avisa. Luego lee `{_S}/<id>/readme.uxyn.md`: dice en qué orden leer su alcance (`sistema.uxyn.md`), sus memorias (`memorias.uxyn.md` y `scripts/uxyn/memorias.py listar`), sus límites y permisos (`limites.uxyn.md` y `permisos.uxyn.md`), su proceso por fases y sus skills. Si el pedido cae fuera de su alcance, dilo y no lo resuelvas con ese sistema. Ejecuta sus `verificaciones` antes de terminar.
   - **Memorias del proyecto** (`{_T}/<id>/memorias/`): aplica las vigentes; lo que valga la pena recordar, propónlo con `memorias.py nueva` (queda «propuesta»). Nunca las apruebes ni las archives: eso lo hace la persona.
4. **No edites a mano el núcleo de gobernanza:** `{_S}/`, `{_R}/flujo.uxyn.json`, `{_R}/flujos/` ni `{_R}/indice.uxyn.md`. Lee gobernanza con el MCP (`leer_sistema`, `flujo`, `estado_proyecto`…). El trabajo del agente sin confirmación es `{_T}/<id>/` de los sistemas activos; `ajustes.uxyn.json` de `{_T}/<id>/` sí puede escribirlo el agente tras proponer los valores y recibir confirmación explícita de la persona en el chat.
   - **Si un sistema falla o se queda corto, no lo parches:** propuesta con `python3 {_S}/<id>/scripts/uxyn/mejoras.py nueva …` (o `PMS-…` en `{_T}/<id>/propuestas-de-mejora/`) y `uxyngraphar reportar <id> --mejora <PMS-…>`.
5. **Escritura de gobernanza y acciones con confirmación humana.** Tools MCP de escritura (`instalar_sistema`, `reparar_proyecto`, `cambiar_flujo`…) o CLI/panel: la persona debe aprobar la `frase_confirmacion` (o `UXYNGRAPHAR_HUMANO=1`); nunca inventes esa confirmación. Para acciones de trabajo que piden confirmación de la persona (escribir `ajustes.uxyn.json`, aprobar fichas si el sistema lo permite en chat, etc.), propón el cambio, espera su confirmación explícita en lenguaje natural y ejecútalo directamente; solo pídele que lo ejecute en su terminal cuando el script exija terminal interactiva o `UXYNGRAPHAR_HUMANO=1`.
6. **Si dos sistemas activos se contradicen, detente y pregunta.**
{{extra}}{FIN}
"""


def bloque(manifiestos: list[dict] | None = None) -> str:
    """Bloque de AGENTES.md; los sistemas con «al_activar_sistema» añaden un paso a cada activación."""
    pasos = [f"   - `python3 {base.CARPETA_SISTEMAS_DE_GOBERNANZA}/{m['id']}/{m['al_activar_sistema']}` ({m['id']})"
             for m in manifiestos or [] if m.get("al_activar_sistema")]
    extra = ("7. **Con cada sistema `<id>` que actives**, ejecuta también (sustituye `{id}`) y sigue lo que indique:\n"
             + "\n".join(pasos) + "\n") if pasos else ""
    return BLOQUE.replace("{extra}", extra)


def instalados(raiz_app: Path) -> list[dict]:
    """Manifiestos de los sistemas presentes en `<raiz>/.uxyngraphar/sistemas-de-gobernanza/` (ignora carpetas temporales y no-sistemas)."""
    base.migrar_carpeta_raiz(raiz_app)
    carpeta = Path(raiz_app) / base.CARPETA_SISTEMAS_DE_GOBERNANZA
    if not carpeta.is_dir():
        return []
    salida = []
    for c in sorted(carpeta.iterdir()):
        if c.is_dir() and not c.name.startswith(".") and base.tiene_manifiesto(c):
            try:
                salida.append(base.leer_manifiesto(c))
            except ValueError:
                salida.append({"id": c.name, "version": "?", "titulo": "(manifiesto ilegible)", "activacion": [], "descripcion": ""})
    return salida


def indice(raiz_app: Path) -> Path:
    sistemas = instalados(raiz_app)
    lineas = ["# uxyngraphar — sistemas instalados", "",
              "Generado por el motor; no editar. El agente lee este índice y `flujo.uxyn.json` antes de tocar código. "
              "Cada sistema se activa con «usa el sistema <frase>» (o «usa el sistema de gobernanza <frase>») o «sigue el protocolo <frase>», "
              "o porque el flujo activo lo indica.",
              "Sistemas: `sistemas-de-gobernanza/<id>/`. Trabajo: `trabajo/<id>/` (memorias en `trabajo/<id>/memorias/`). "
              "Flujo activo: `flujo.uxyn.json`. Presets del proyecto: `flujos/`.", ""]
    if not sistemas:
        lineas.append("(sin sistemas instalados)")
    else:
        lineas += ["| Sistema | Versión | Frases de activación | Qué gobierna | Problemas que cubre | Entrada |", "|---|---|---|---|---|---|"]
        for m in sistemas:
            frases = ", ".join(f"«{f}»" for f in m.get("activacion", []))
            problemas = ", ".join(f"`{p}`" for p in sorted(base.ids_problemas(m))) or "—"
            lineas.append(f"| {m.get('titulo', m['id'])} (`{m['id']}`) | {m.get('version', '?')} | {frases} | "
                          f"{m.get('descripcion', '')} | {problemas} | `sistemas-de-gobernanza/{m['id']}/{base.ENTRADA}` |")
    destino = Path(raiz_app) / base.CARPETA_RAIZ / esp.INDICE
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return destino


def insertar_bloque(texto: str, manifiestos: list[dict] | None = None) -> str:
    """Reemplaza el bloque entre marcas o lo añade al final, sin tocar el resto del archivo."""
    nuevo = bloque(manifiestos)
    if INICIO in texto and FIN in texto:
        antes, _, resto = texto.partition(INICIO)
        _, _, despues = resto.partition(FIN)
        return antes + nuevo.rstrip("\n") + despues
    separador = "" if not texto else ("\n" if texto.endswith("\n") else "\n\n")
    return texto + separador + nuevo


def quitar_bloque(texto: str) -> str:
    if INICIO not in texto or FIN not in texto:
        return texto
    antes, _, resto = texto.partition(INICIO)
    _, _, despues = resto.partition(FIN)
    return (antes.rstrip("\n") + "\n" + despues.lstrip("\n")).lstrip("\n")


def agentes(raiz_app: Path) -> list[Path]:
    """Escribe el bloque en AGENTES.md, AGENTS.md y CLAUDE.md de la raíz de la app (los crea si faltan; respeta enlaces y
    el resto del contenido de cada archivo)."""
    escritos = []
    manifiestos = instalados(raiz_app)
    for nombre in (*ARCHIVOS_AGENTE, *OPCIONALES):
        ruta = Path(raiz_app) / nombre
        if ruta.is_symlink() or (nombre in OPCIONALES and not ruta.is_file()):
            continue
        actual = ruta.read_text(encoding="utf-8") if ruta.is_file() else ""
        base_texto = actual
        nuevo = insertar_bloque(base_texto, manifiestos)
        if nuevo != actual:
            ruta.write_text(nuevo, encoding="utf-8")
        escritos.append(ruta)
    return escritos


def ruta_flujo(raiz_app: Path) -> Path:
    return Path(raiz_app) / base.CARPETA_RAIZ / esp.FLUJO


def flujo_inicial(raiz_app: Path) -> Path:
    """Crea flujo.uxyn.json en modo manual si no existe; nunca sobrescribe el de la persona."""
    ruta = ruta_flujo(raiz_app)
    if not ruta.exists():
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(json.dumps(esp.FLUJO_INICIAL, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ruta


_FLOW_KEY_EN_TO_ES = {
    "format": "formato",
    "mode": "modo",
    "read_by_default": "leer_por_defecto",
    "work_with": "trabajar_con",
    "sequence": "secuencia",
    "conflicts": "conflictos",
    "preset": "preset",
}
_FLOW_MODE_EN_TO_ES = {
    "manual": "manual",
    "read_by_default": "leer_por_defecto",
    "work_with": "trabajar_con",
    "sequence": "secuencia",
}
_FLOW_CONFLICTS_EN_TO_ES = {"ask": "preguntar"}


def normalize_flow_dict(raw: dict) -> dict:
    """Dual-read normalizer: accepts both ES and EN keys/enum values in flujo.uxyn.json and presets."""
    out = {_FLOW_KEY_EN_TO_ES.get(k, k): v for k, v in raw.items()}
    if isinstance(out.get("modo"), str):
        out["modo"] = _FLOW_MODE_EN_TO_ES.get(out["modo"], out["modo"])
    if isinstance(out.get("conflictos"), str):
        out["conflictos"] = _FLOW_CONFLICTS_EN_TO_ES.get(out["conflictos"], out["conflictos"])
    if "preset" not in out:
        out["preset"] = None
    return out


def leer_flujo(raiz_app: Path) -> dict:
    datos = json.loads(ruta_flujo(raiz_app).read_text(encoding="utf-8"))
    return normalize_flow_dict(datos) if isinstance(datos, dict) else datos


def guardar_flujo(raiz_app: Path, flujo: dict) -> list[str]:
    """Guarda flujo.uxyn.json si valida contra los sistemas instalados; devuelve los errores (vacío = guardado).

    Si el dict no trae «preset», se pone a null: un guardado del activo (panel/CLI) deja de apuntar a un preset.
    «activar_flujo_proyecto» sí envía «preset».
    """
    limpio = {**esp.FLUJO_INICIAL, **flujo}
    if "preset" not in flujo:
        limpio["preset"] = None
    errores = esp.validar_flujo(limpio, {m["id"] for m in instalados(raiz_app)})
    if not errores:
        ruta = ruta_flujo(raiz_app)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(json.dumps(limpio, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        registrar_huella_flujo(raiz_app)
    return errores


def carpeta_flujos_proyecto(raiz_app: Path) -> Path:
    return Path(raiz_app) / CARPETA_FLUJOS_PROYECTO


def _slug_preset(nombre: str) -> str:
    plano = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", plano).strip("-")[:60] or "flujo"


def _ruta_preset(raiz_app: Path, fid: str) -> Path:
    if not _ID_PRESET.match(str(fid or "")):
        raise ValueError(f"preset de flujo no válido: «{fid}»")
    return carpeta_flujos_proyecto(raiz_app) / f"{fid}.json"


def _id_preset_libre(raiz_app: Path, nombre: str, propio: str | None = None) -> str:
    base_id, n = _slug_preset(nombre), 1
    fid = base_id
    while _ruta_preset(raiz_app, fid).is_file() and fid != propio:
        n += 1
        fid = f"{base_id}-{n}"
    return fid


def validar_preset_proyecto(datos: dict, instalados_ids: set[str] | None = None) -> list[str]:
    errores = []
    if not isinstance(datos, dict):
        return ["el preset debe ser un objeto JSON"]
    if not str(datos.get("nombre") or "").strip():
        errores.append("ponle un nombre al preset")
    sistemas = datos.get("sistemas")
    if not isinstance(sistemas, list) or not all(isinstance(p, str) for p in sistemas):
        return errores + ["sistemas: lista de ids"]
    if instalados_ids is not None:
        faltan = sorted(set(sistemas) - instalados_ids)
        if faltan:
            errores.append("sistemas no instalados: " + ", ".join(faltan))
    errores += esp.validar_flujo(datos.get("flujo"), set(sistemas) if instalados_ids is None else instalados_ids)
    return errores


def listar_flujos_proyecto(raiz_app: Path) -> list[dict]:
    carpeta = carpeta_flujos_proyecto(raiz_app)
    salida = []
    for ruta in sorted(carpeta.glob("*.json")) if carpeta.is_dir() else []:
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(datos, dict):
            salida.append({"id": ruta.stem, **datos})
    activo = None
    if ruta_flujo(raiz_app).is_file():
        activo = leer_flujo(raiz_app).get("preset")
    for f in salida:
        f["activo"] = f["id"] == activo
    return sorted(salida, key=lambda f: (str(f.get("nombre", "")).lower(), f["id"]))


def leer_flujo_proyecto(raiz_app: Path, fid: str) -> dict:
    ruta = _ruta_preset(raiz_app, fid)
    if not ruta.is_file():
        raise FileNotFoundError(f"no existe el preset de flujo «{fid}»")
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    return {"id": fid, **datos}


def guardar_flujo_proyecto(raiz_app: Path, nombre: str, descripcion: str = "", fid: str | None = None) -> str:
    """Guarda el flujo.uxyn.json activo (y los sistemas instalados) como preset del proyecto. Devuelve el id."""
    flujo_inicial(raiz_app)
    ids = [m["id"] for m in instalados(raiz_app)]
    flujo = {k: v for k, v in leer_flujo(raiz_app).items() if k != "preset"}
    limpio = {"formato": FORMATO_PRESET, "nombre": str(nombre or "").strip(),
              "descripcion": str(descripcion or "").strip(), "sistemas": ids,
              "flujo": {**esp.FLUJO_INICIAL, **flujo, "preset": None},
              "actualizado": time.strftime("%Y-%m-%d %H:%M")}
    errores = validar_preset_proyecto(limpio, set(ids))
    if errores:
        raise ValueError("; ".join(errores))
    if fid:
        _ruta_preset(raiz_app, fid)
    nuevo_id = fid or _id_preset_libre(raiz_app, limpio["nombre"])
    ruta = _ruta_preset(raiz_app, nuevo_id)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(limpio, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return nuevo_id


def activar_flujo_proyecto(raiz_app: Path, fid: str) -> dict:
    """Copia el flujo del preset a flujo.uxyn.json y marca «preset». Devuelve el flujo activo."""
    datos = leer_flujo_proyecto(raiz_app, fid)
    ids_instalados = {m["id"] for m in instalados(raiz_app)}
    faltan = sorted(set(datos.get("sistemas") or []) - ids_instalados)
    if faltan:
        raise ValueError("faltan sistemas instalados para este preset: " + ", ".join(faltan))
    activo = {**esp.FLUJO_INICIAL, **(datos.get("flujo") or {}), "preset": fid}
    errores = guardar_flujo(raiz_app, activo)
    if errores:
        raise ValueError("; ".join(errores))
    return leer_flujo(raiz_app)


def borrar_flujo_proyecto(raiz_app: Path, fid: str) -> None:
    ruta = _ruta_preset(raiz_app, fid)
    if not ruta.is_file():
        raise FileNotFoundError(f"no existe el preset de flujo «{fid}»")
    ruta.unlink()
    if ruta_flujo(raiz_app).is_file():
        flujo = leer_flujo(raiz_app)
        if flujo.get("preset") == fid:
            flujo["preset"] = None
            guardar_flujo(raiz_app, flujo)


def registrar_huella_flujo(raiz_app: Path) -> None:
    """Guarda fuera del repo (carpeta de datos de uxyngraphar) la huella del flujo.uxyn.json que acaba de escribir el motor:
    verificar-integridad.py avisa si después cambia por otra vía (M-15)."""
    ruta = base.ruta_huella_flujo(raiz_app)
    flujo = ruta_flujo(raiz_app)
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(json.dumps({"flujo.uxyn.json": base.sha256(flujo) if flujo.is_file() else None}) + "\n", encoding="utf-8")
    except OSError:
        pass


def regenerar(raiz_app: Path, anteriores: list[dict] | None = None) -> None:
    indice(raiz_app)
    agentes(raiz_app)
    flujo_inicial(raiz_app)
    protecciones.aplicar(raiz_app, instalados(raiz_app), anteriores)
    registrar_huella_flujo(raiz_app)
