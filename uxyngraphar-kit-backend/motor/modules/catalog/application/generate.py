"""Engine-generated files in a target repo: `.uxyngraphar/indice.uxyn.md`, the `AGENTES.md`/`AGENTS.md`/`CLAUDE.md`
block, and the initial `flujo.uxyn.json`. The block is identical across all three agent files so each agent
reads the full protocol directly without relying on cross-file pointers."""

from __future__ import annotations

import json
import re
import time
import unicodedata
from pathlib import Path

import protections
import specification as spec

base = spec.base
START_MARKER = "<!-- uxyngraphar:inicio -->"
END_MARKER = "<!-- uxyngraphar:fin -->"
AGENT_FILES = ("AGENTES.md", "AGENTS.md", "CLAUDE.md")
OPTIONAL_AGENT_FILES = (".github/copilot-instructions.md", "GEMINI.md")
_R = base.CARPETA_RAIZ
_S = base.CARPETA_SISTEMAS_DE_GOBERNANZA
_T = base.CARPETA_TRABAJO
PROJECT_FLOWS_DIR = f"{_R}/flujos"
_PRESET_ID = re.compile(r"^[a-z0-9][a-z0-9-]*$")
PRESET_FORMAT = 1

AGENT_BLOCK = f"""{START_MARKER}
## uxyngraphar — núcleo de proceso y sistemas de gobernanza

Este proyecto tiene gobernanza en `{_R}/` (índice: `{_R}/indice.uxyn.md`). **Antes de editar código del proyecto**, pasa por este protocolo. Rutas relativas a la carpeta de este archivo.

0. **Núcleo motor (siempre, cada pedido) — ciclo completo (ADR-0019):**
   1. Lee `{_R}/proceso/ESTADO.md` (si falta: `uxyngraphar estado-sesion --escribir`).
   2. Clasifica el pedido en lenguaje natural: `uxyngraphar vinculador clasificar --texto "…" --json` o MCP `classify_request`. Si es ambiguo o hay PRE abiertas → `uxyngraphar pregunta …` / MCP `list_questions`/`resolve_question`; no improvises el acto.
   3. Con acto claro: `vinculador ruta --acto <acto>` o MCP `route_act`. Actos: `consultar`, `usar-herramienta`, `planificar`, `continuar-plan`, `crear`, `editar`, `corregir`, `mejorar-docs`, `auditar`, `adoptar`, `operar`, `revisar-pendientes`, `crear-sistema`.
   4. Según destino motor: **PLN** (`uxyngraphar plan …` / `list_plans`…), **INS** (`uxyngraphar instruccion …` / `list_instructions`, `approve_instruction` — aprobar exige humano), **HER** (`uxyngraphar herramienta …`; si no hay HER vigente → PRO o INS), **PENDIENTES** (`uxyngraphar pendientes` / `list_pending`). Áreas mínimas: `{_R}/proceso/AREAS.md` / `uxyngraphar area …`.
   5. Ejecuta solo anclas de la INS/HER autorizada. Sistemas de **catálogo** del proyecto (capa 2) se aplican después, si el flujo o el pedido los activan; el núcleo no impone dominios.
   6. **Antes de terminar:** `uxyngraphar verificar-cierre` (MCP `verify_close`). R-16: prohibido efecto aplicado + ficha aún pendiente.
   - Orquestación nativa (no sistemas instalables): `vinculador-de-procesos`, `planes-de-implementacion`, `instrucciones-aprobadas`, `preguntas-de-clarificacion`, `revision-humana`, `herramientas-autorizadas` (runtime). Guía: `PROCESO-NUCLEO.md` (ADR-0018/0019).
1. **Entrada obligatoria (cada pedido):** lee `{_R}/indice.uxyn.md`, `{_R}/flujo.uxyn.json` y, si existe, lista `{_R}/flujos/` (presets del proyecto). No empieces a desarrollar hasta saber qué sistemas opcionales aplican **después** del núcleo.
2. **Qué sistemas de catálogo aplicar (prioridad):**
   - Si el pedido nombra un sistema o protocolo («usa el sistema de gobernanza <frase>», «usa el sistema <frase>», «sigue el protocolo <frase>»; frases en `indice.uxyn.md`), **activa esos** aunque el flujo diga otra cosa.
   - Si no nombra ninguno, sigue el modo de `flujo.uxyn.json` (el núcleo motor ya se aplicó en el paso 0):
     - `trabajar_con`: sistema de catálogo **adicional** que se aplica en cada pedido (no sustituye al núcleo); si el pedido nombra otros, aplícalos también.
     - `secuencia`: recorre esos sistemas en orden.
     - `leer_por_defecto`: lee el `readme.uxyn.md` de esos sistemas en cada pedido; aplica solo los nombrados (y pregunta si el pedido pide trabajo sin nombrar ninguno).
     - `manual`: **no inventes un sistema ni codifiques a ciegas.** Pregunta qué sistema o preset usar (recomienda con base en `indice.uxyn.md` y en `{_R}/flujos/`); el núcleo (paso 0) sigue activo; solo omite sistemas de catálogo si la persona lo autoriza de forma explícita en ese pedido.
   - Si hay varios presets en `{_R}/flujos/` y no está claro, o el pedido pide cambiar de flujo: lista, recomienda, pregunta activar / guardar el actual / quitar. **No escribas** `flujo.uxyn.json` ni `{_R}/flujos/` tú: indica el comando (`uxyngraphar flujo …`) o el panel; lo decide la persona.
3. **Al activar un sistema `<id>`:** ejecuta `python3 {_S}/<id>/scripts/uxyn/verificar-integridad.py`; si falla, detente y avisa. Luego lee `{_S}/<id>/readme.uxyn.md`: dice en qué orden leer su alcance (`sistema.uxyn.md`), sus memorias (`memorias.uxyn.md` y `scripts/uxyn/memorias.py listar`), sus límites y permisos (`limites.uxyn.md` y `permisos.uxyn.md`), su proceso por fases y sus skills. Si el pedido cae fuera de su alcance, dilo y no lo resuelvas con ese sistema. Ejecuta sus `verificaciones` antes de terminar.
   - **Memorias del proyecto** (`{_T}/<id>/memorias/`): aplica las vigentes; lo que valga la pena recordar, propónlo con `memorias.py nueva` (queda «propuesta»). Nunca las apruebes ni las archives: eso lo hace la persona.
4. **No edites a mano el núcleo de gobernanza ni el de proceso:** `{_S}/`, `{_R}/flujo.uxyn.json`, `{_R}/flujos/`, `{_R}/indice.uxyn.md`, `{_R}/proceso/MAPA-DE-VINCULOS.md`, `{_R}/proceso/PLANES.md`, `{_R}/proceso/ESTADO.md`, `{_R}/proceso/PENDIENTES.md`, `{_R}/proceso/AREAS.md`. Lee con MCP/CLI del núcleo (`classify_request`, `route_act`, `list_plans`, `list_instructions`, `verify_close`…). El trabajo del agente sin confirmación es `{_T}/<id>/` de los sistemas activos y las fichas de proceso vía CLI/MCP; `ajustes.uxyn.json` de `{_T}/<id>/` o `{_R}/proceso/` sí puede escribirlo el agente tras proponer los valores y recibir confirmación explícita de la persona en el chat.
   - **Si un sistema falla o se queda corto, no lo parches:** propuesta con `python3 {_S}/<id>/scripts/uxyn/mejoras.py nueva …` (o `PMS-…` en `{_T}/<id>/propuestas-de-mejora/`) y `uxyngraphar report <id> --improvement <PMS-…>`.
5. **Escritura de gobernanza y acciones con confirmación humana.** Tools MCP de escritura (`install_system`, `repair_project`, `change_flow`, `approve_plan`, `approve_instruction`…) o CLI/panel: la persona debe aprobar la `confirmation_phrase` (o `UXYNGRAPHAR_HUMANO=1`); nunca inventes esa confirmación. Para acciones de trabajo que piden confirmación de la persona (escribir `ajustes.uxyn.json`, aprobar fichas, etc.), propón el cambio, espera su confirmación explícita en lenguaje natural y ejecútalo directamente; solo pídele que lo ejecute en su terminal cuando el script exija terminal interactiva o `UXYNGRAPHAR_HUMANO=1`.
6. **Si dos sistemas activos se contradicen, detente y pregunta.**
{{extra}}{END_MARKER}
"""


def render_agent_block(manifests: list[dict] | None = None) -> str:
    """Render the agent governance block, appending any `al_activar_sistema` hooks."""
    steps = [
        f"   - `python3 {base.CARPETA_SISTEMAS_DE_GOBERNANZA}/{m['id']}/{m['al_activar_sistema']}` ({m['id']})"
        for m in manifests or [] if m.get("al_activar_sistema")
    ]
    extra = ("7. **Con cada sistema `<id>` que actives**, ejecuta también (sustituye `{id}`) y sigue lo que indique:\n" + "\n".join(steps) + "\n") if steps else ""
    return AGENT_BLOCK.replace("{extra}", extra)


def installed_systems(app_root: Path) -> list[dict]:
    """Return manifests of systems installed under `<app_root>/.uxyngraphar/sistemas-de-gobernanza/`."""
    base.migrar_carpeta_raiz(app_root)
    systems_dir = Path(app_root) / base.CARPETA_SISTEMAS_DE_GOBERNANZA
    if not systems_dir.is_dir():
        return []
    result = []
    for folder in sorted(systems_dir.iterdir()):
        if folder.is_dir() and not folder.name.startswith(".") and base.tiene_manifiesto(folder):
            try:
                result.append(base.leer_manifiesto(folder))
            except ValueError:
                result.append({"id": folder.name, "version": "?", "titulo": "(manifiesto ilegible)", "activacion": [], "descripcion": ""})
    return result


def write_index(app_root: Path) -> Path:
    systems = installed_systems(app_root)
    lines = [
        "# uxyngraphar — sistemas instalados", "",
        "Generado por el motor; no editar. El agente lee este índice y `flujo.uxyn.json` antes de tocar código. "
        "Cada sistema se activa con «usa el sistema <frase>» (o «usa el sistema de gobernanza <frase>») o «sigue el protocolo <frase>», "
        "o porque el flujo activo lo indica.",
        "Sistemas: `sistemas-de-gobernanza/<id>/`. Trabajo: `trabajo/<id>/` (memorias en `trabajo/<id>/memorias/`). "
        "Flujo activo: `flujo.uxyn.json`. Presets del proyecto: `flujos/`.", "",
    ]
    if not systems:
        lines.append("(sin sistemas instalados)")
    else:
        lines += ["| Sistema | Versión | Frases de activación | Qué gobierna | Problemas que cubre | Entrada |", "|---|---|---|---|---|---|"]
        for manifest in systems:
            phrases = ", ".join(f"«{phrase}»" for phrase in manifest.get("activacion", []))
            problems = ", ".join(f"`{prob}`" for prob in sorted(base.ids_problemas(manifest))) or "—"
            lines.append(
                f"| {manifest.get('titulo', manifest['id'])} (`{manifest['id']}`) | {manifest.get('version', '?')} | {phrases} | "
                f"{manifest.get('descripcion', '')} | {problems} | `sistemas-de-gobernanza/{manifest['id']}/{base.ENTRADA}` |"
            )
    target = Path(app_root) / base.CARPETA_RAIZ / spec.INDEX_FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target


def insert_block(text: str, manifests: list[dict] | None = None) -> str:
    """Replace the block between sentinel markers or append it without touching surrounding content."""
    updated = render_agent_block(manifests)
    if START_MARKER in text and END_MARKER in text:
        before, _, rest = text.partition(START_MARKER)
        _, _, after = rest.partition(END_MARKER)
        return before + updated.rstrip("\n") + after
    separator = "" if not text else ("\n" if text.endswith("\n") else "\n\n")
    return text + separator + updated


def remove_block(text: str) -> str:
    if START_MARKER not in text or END_MARKER not in text:
        return text
    before, _, rest = text.partition(START_MARKER)
    _, _, after = rest.partition(END_MARKER)
    return (before.rstrip("\n") + "\n" + after.lstrip("\n")).lstrip("\n")


def sync_agent_files(app_root: Path) -> list[Path]:
    """Write the governance block into `AGENTES.md`, `AGENTS.md`, `CLAUDE.md`, and existing optional files."""
    written = []
    manifests = installed_systems(app_root)
    for filename in (*AGENT_FILES, *OPTIONAL_AGENT_FILES):
        target = Path(app_root) / filename
        if target.is_symlink() or (filename in OPTIONAL_AGENT_FILES and not target.is_file()):
            continue
        current = target.read_text(encoding="utf-8") if target.is_file() else ""
        updated = insert_block(current, manifests)
        if updated != current:
            target.write_text(updated, encoding="utf-8")
        written.append(target)
    return written


def flow_path(app_root: Path) -> Path:
    return Path(app_root) / base.CARPETA_RAIZ / spec.FLOW_FILE


def ensure_initial_flow(app_root: Path) -> Path:
    """Create `flujo.uxyn.json` in `manual` mode if missing; never overwrite an existing one."""
    target = flow_path(app_root)
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(spec.INITIAL_FLOW, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target


_FLOW_KEY_EN_TO_ES = {
    "format": "formato", "mode": "modo", "read_by_default": "leer_por_defecto",
    "work_with": "trabajar_con", "sequence": "secuencia", "conflicts": "conflictos", "preset": "preset",
}
_FLOW_MODE_EN_TO_ES = {"manual": "manual", "read_by_default": "leer_por_defecto", "work_with": "trabajar_con", "sequence": "secuencia"}
_FLOW_CONFLICTS_EN_TO_ES = {"ask": "preguntar"}


def normalize_flow_dict(raw: dict) -> dict:
    """Dual-read normalizer accepting both ES and EN keys/enum values in `flujo.uxyn.json` and presets."""
    out = {_FLOW_KEY_EN_TO_ES.get(k, k): v for k, v in raw.items()}
    if isinstance(out.get("modo"), str):
        out["modo"] = _FLOW_MODE_EN_TO_ES.get(out["modo"], out["modo"])
    if isinstance(out.get("conflictos"), str):
        out["conflictos"] = _FLOW_CONFLICTS_EN_TO_ES.get(out["conflictos"], out["conflictos"])
    if "preset" not in out:
        out["preset"] = None
    return out


def read_flow(app_root: Path) -> dict:
    data = json.loads(flow_path(app_root).read_text(encoding="utf-8"))
    return normalize_flow_dict(data) if isinstance(data, dict) else data


def save_flow(app_root: Path, flow: dict) -> list[str]:
    """Validate and write `flujo.uxyn.json` against installed systems; return validation errors."""
    cleaned = {**spec.INITIAL_FLOW, **flow}
    if "preset" not in flow:
        cleaned["preset"] = None
    errors = spec.validate_flow(cleaned, {m["id"] for m in installed_systems(app_root)})
    if not errors:
        target = flow_path(app_root)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(cleaned, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        record_flow_fingerprint(app_root)
    return errors


def project_flows_dir(app_root: Path) -> Path:
    return Path(app_root) / PROJECT_FLOWS_DIR


def _preset_slug(name: str) -> str:
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-")[:60] or "flujo"


def _preset_path(app_root: Path, preset_id: str) -> Path:
    if not _PRESET_ID.match(str(preset_id or "")):
        raise ValueError(f"preset de flujo no válido: «{preset_id}»")
    return project_flows_dir(app_root) / f"{preset_id}.json"


def _free_preset_id(app_root: Path, name: str, own: str | None = None) -> str:
    base_id, counter = _preset_slug(name), 1
    preset_id = base_id
    while _preset_path(app_root, preset_id).is_file() and preset_id != own:
        counter += 1
        preset_id = f"{base_id}-{counter}"
    return preset_id


def validate_project_preset(data: dict, installed_ids: set[str] | None = None) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["el preset debe ser un objeto JSON"]
    if not str(data.get("nombre") or "").strip():
        errors.append("ponle un nombre al preset")
    systems = data.get("sistemas")
    if not isinstance(systems, list) or not all(isinstance(item, str) for item in systems):
        return errors + ["sistemas: lista de ids"]
    if installed_ids is not None:
        missing = sorted(set(systems) - installed_ids)
        if missing:
            errors.append("sistemas no instalados: " + ", ".join(missing))
    errors += spec.validate_flow(data.get("flujo"), set(systems) if installed_ids is None else installed_ids)
    return errors


def list_project_flows(app_root: Path) -> list[dict]:
    folder = project_flows_dir(app_root)
    result = []
    for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict):
            result.append({"id": path.stem, **data})
    active = read_flow(app_root).get("preset") if flow_path(app_root).is_file() else None
    for item in result:
        item["activo"] = item["id"] == active
    return sorted(result, key=lambda item: (str(item.get("nombre", "")).lower(), item["id"]))


def read_project_flow(app_root: Path, preset_id: str) -> dict:
    path = _preset_path(app_root, preset_id)
    if not path.is_file():
        raise FileNotFoundError(f"no existe el preset de flujo «{preset_id}»")
    return {"id": preset_id, **json.loads(path.read_text(encoding="utf-8"))}


def save_project_flow(app_root: Path, name: str, description: str = "", preset_id: str | None = None) -> str:
    """Save the active `flujo.uxyn.json` and installed systems as a project preset; return its id."""
    ensure_initial_flow(app_root)
    ids = [m["id"] for m in installed_systems(app_root)]
    flow = {k: v for k, v in read_flow(app_root).items() if k != "preset"}
    payload = {
        "formato": PRESET_FORMAT, "nombre": str(name or "").strip(), "descripcion": str(description or "").strip(),
        "sistemas": ids, "flujo": {**spec.INITIAL_FLOW, **flow, "preset": None},
        "actualizado": time.strftime("%Y-%m-%d %H:%M"),
    }
    errors = validate_project_preset(payload, set(ids))
    if errors:
        raise ValueError("; ".join(errors))
    if preset_id:
        _preset_path(app_root, preset_id)
    new_id = preset_id or _free_preset_id(app_root, payload["nombre"])
    target = _preset_path(app_root, new_id)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return new_id


def activate_project_flow(app_root: Path, preset_id: str) -> dict:
    """Copy a project preset into `flujo.uxyn.json` and mark its `preset` field; return active flow."""
    data = read_project_flow(app_root, preset_id)
    installed_ids = {m["id"] for m in installed_systems(app_root)}
    missing = sorted(set(data.get("sistemas") or []) - installed_ids)
    if missing:
        raise ValueError("faltan sistemas instalados para este preset: " + ", ".join(missing))
    active = {**spec.INITIAL_FLOW, **(data.get("flujo") or {}), "preset": preset_id}
    errors = save_flow(app_root, active)
    if errors:
        raise ValueError("; ".join(errors))
    return read_flow(app_root)


def delete_project_flow(app_root: Path, preset_id: str) -> None:
    path = _preset_path(app_root, preset_id)
    if not path.is_file():
        raise FileNotFoundError(f"no existe el preset de flujo «{preset_id}»")
    path.unlink()
    if flow_path(app_root).is_file():
        flow = read_flow(app_root)
        if flow.get("preset") == preset_id:
            flow["preset"] = None
            save_flow(app_root, flow)


def record_flow_fingerprint(app_root: Path) -> None:
    """Store the SHA-256 fingerprint of `flujo.uxyn.json` outside the repo for external-edit detection."""
    fp_path = base.ruta_huella_flujo(app_root)
    target = flow_path(app_root)
    try:
        fp_path.parent.mkdir(parents=True, exist_ok=True)
        fp_path.write_text(json.dumps({"flujo.uxyn.json": base.sha256(target) if target.is_file() else None}) + "\n", encoding="utf-8")
    except OSError:
        pass


def regenerate(app_root: Path, previous: list[dict] | None = None) -> None:
    (indice if indice is not _ORIG_INDEX else write_index)(app_root)
    (agentes if agentes is not _ORIG_AGENTS else sync_agent_files)(app_root)
    (flujo_inicial if flujo_inicial is not _ORIG_INIT_FLOW else ensure_initial_flow)(app_root)
    protections.aplicar(app_root, installed_systems(app_root), previous)
    record_flow_fingerprint(app_root)


# 1.x compatibility aliases
esp, protecciones = spec, protections
INICIO, FIN, ARCHIVOS_AGENTE, OPCIONALES = START_MARKER, END_MARKER, AGENT_FILES, OPTIONAL_AGENT_FILES
CARPETA_FLUJOS_PROYECTO, FORMATO_PRESET, BLOQUE = PROJECT_FLOWS_DIR, PRESET_FORMAT, AGENT_BLOCK
bloque, instalados, indice, insertar_bloque, quitar_bloque = render_agent_block, installed_systems, write_index, insert_block, remove_block
agentes, ruta_flujo, flujo_inicial, leer_flujo, guardar_flujo = sync_agent_files, flow_path, ensure_initial_flow, read_flow, save_flow
_ORIG_INDEX, _ORIG_AGENTS, _ORIG_INIT_FLOW = write_index, sync_agent_files, ensure_initial_flow
carpeta_flujos_proyecto, validar_preset_proyecto, listar_flujos_proyecto = project_flows_dir, validate_project_preset, list_project_flows
leer_flujo_proyecto, guardar_flujo_proyecto, activar_flujo_proyecto = read_project_flow, save_project_flow, activate_project_flow
borrar_flujo_proyecto, registrar_huella_flujo, regenerar = delete_project_flow, record_flow_fingerprint, regenerate
