"""Always-on act linker: classify natural language and route to motor core or installed systems."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

from . import work_paths as wp

_MOTOR_IDS = {
    "motor:planner": ("planner", "motor-planner", "núcleo planificador del motor"),
    "motor:instructions": ("instructions", "motor-instructions", "núcleo de instrucciones INS-*"),
    "motor:tools": ("tools", "motor-tools", "núcleo de herramientas autorizadas HER-*"),
    "motor:inbox": ("inbox", "motor-inbox", "bandeja humana de pendientes"),
    "motor:clarify": ("clarify", "motor-clarify", "clarificación PRE-*"),
    "motor:areas": ("areas", "motor-areas", "mapa mínimo de áreas"),
    "motor:session": ("session", "motor-session", "estado de sesión"),
    "motor:close": ("close", "motor-close", "verificar cierre"),
}

_FAMILY_DEFAULT_MOMENTS: dict[str, list[str]] = {
    "proceso": ["orient", "plan", "close"],
    "codigo": ["implement", "close"],
    "arquitectura": ["clarify", "implement"],
    "documentacion": ["clarify", "close"],
    "seguridad": ["implement", "health"],
    "producto": ["clarify", "implement"],
    "plataforma": ["orient", "health"],
}

_STOPWORDS = {
    "de", "la", "el", "en", "y", "a", "los", "las", "del", "un", "una",
    "por", "para", "con", "sin", "sobre", "al", "se", "su", "sus", "que",
    "sistema", "gobernanza", "proyecto", "repo", "repositorio",
}

_CLASSIFY_RULES: list[tuple[str, float, list[str]]] = [
    ("continuar-plan", 0.95, [r"\bcontinuar\s+plan\b", r"\bretomar\s+plan\b", r"\bsiguiente\s+paso\b", r"\bpln-"]),
    ("usar-herramienta", 0.9, [r"\busa(r)?\s+la\s+herramienta\b", r"\bherramienta\s+autorizada\b", r"\bher-"]),
    ("revisar-pendientes", 0.9, [r"\bpendientes\b", r"\bbandeja\b", r"\brevisi[oó]n\s+humana\b", r"\bqu[eé]\s+falta\s+aprobar\b"]),
    ("crear-sistema", 0.9, [r"\bcrear\s+(un\s+)?sistema\b", r"\bnuevo\s+sistema\s+de\s+gobernanza\b", r"\bsdg-", r"\bgenerar\s+sistema\b"]),
    ("planificar", 0.85, [r"\bplanifica", r"\bplan\s+t[eé]cnico\b", r"\bmulti[- ]?sesi[oó]n\b", r"\bvarios\s+m[oó]dulos\b", r"\bm[aá]s\s+de\s+5\s+archivos\b"]),
    ("auditar", 0.85, [
        r"\baudita", r"\binvestiga(r)?\b", r"\bcausa\s+ra[ií]z\b", r"\bcontrasta(r)?\s+docs\b",
        r"\bseguridad\b", r"\bsecretos?\b", r"\bcredenciales?\b", r"\bvulnerabilidad(es)?\b",
        r"\beval[uú]a(r)?\b", r"\banaliza(r)?\b", r"\bdiagnostica(r)?\b",
    ]),
    ("operar", 0.8, [r"\bdespliega", r"\bmigra(r|ci[oó]n)\b", r"\bincidente\b", r"\brunbook\b", r"\bpublica(r)?\b", r"\brollback\b", r"\bbackup\b", r"\brespaldo\b"]),
    ("adoptar", 0.8, [r"\badopta(r)?\b", r"\binstala(r|ci[oó]n)?\b", r"\bconfigura(r)?\b", r"\binicializa(r)?\b", r"\bgobernanza\s+inicial\b", r"\bmapa\s+inicial\b"]),
    ("mejorar-docs", 0.8, [r"\bsolo\s+docs?\b", r"\bdocumenta(r|ndo|ci[oó]n)?\b", r"\breadme\b", r"\bmanual\b", r"\bgu[ií]a\b", r"\bsin\s+tocar\s+c[oó]digo\b"]),
    ("corregir", 0.75, [r"\barregla", r"\bcorrige", r"\bbug\b", r"\berror\b", r"\bfalla\b", r"\bfix\b", r"\bresuelve\b", r"\brepara(r)?\b", r"\bsoluciona(r)?\b", r"\bdepura(r)?\b"]),
    ("editar", 0.7, [r"\bcambia", r"\bmodifica", r"\bactualiza", r"\bedita", r"\brefactoriza(r)?\b", r"\bajusta(r)?\b", r"\brenombra(r)?\b", r"\belimina(r)?\b", r"\bborra(r)?\b"]),
    ("crear", 0.7, [r"\ba[nñ]ade", r"\bagrega(r)?\b", r"\bcrea(r)?\b", r"\bnuev[oa]\b", r"\bimplementa", r"\bgenera(r)?\b", r"\bconstruye\b"]),
    ("consultar", 0.65, [
        r"\bqu[eé]\s+es\b", r"\bc[oó]mo\s+funciona\b", r"\bexplica", r"\bd[oó]nde\s+est[aá]\b",
        r"\bsolo\s+lectura\b", r"\brevisa(r)?\b", r"\bbusca(r)?\b", r"\bconsulta(r)?\b",
        r"\blee(r)?\b", r"\bmuestra\b", r"\bmu[eé]strame\b", r"\blista(r)?\b", r"\bencuentra\b",
        r"\bcomprueba\b", r"\bverifica(r)?\b", r"\?\s*$",
    ]),
]


def _ascii_fold(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", (text or "").lower())
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def _installed_systems(app_root: Path) -> dict[str, dict[str, Any]]:
    """Read metadata (including activation phrases and routing declarations) for installed systems."""
    systems_dir = Path(app_root) / ".uxyngraphar" / "sistemas-de-gobernanza"
    result: dict[str, dict[str, Any]] = {}
    if systems_dir.is_dir():
        for folder in sorted(systems_dir.iterdir()):
            if not folder.is_dir() or folder.name.startswith("."):
                continue
            sid = folder.name
            manifest: dict[str, Any] = {}
            mpath = folder / "sistema.uxyn.json"
            if mpath.is_file():
                try:
                    raw = json.loads(mpath.read_text(encoding="utf-8"))
                    if isinstance(raw, dict):
                        manifest = raw
                except Exception:
                    manifest = {}
            routing = manifest.get("enrutamiento") if isinstance(manifest.get("enrutamiento"), dict) else {}
            acts = [str(a).strip() for a in (routing.get("actos") or manifest.get("actos") or []) if str(a).strip()]
            moments = [str(m).strip() for m in (routing.get("momentos") or manifest.get("momentos") or []) if str(m).strip()]
            family = str(manifest.get("familia") or "").strip().lower()
            if not moments:
                moments = list(_FAMILY_DEFAULT_MOMENTS.get(family, ["implement"]))
            activation = [str(p).strip() for p in (manifest.get("activacion") or []) if str(p).strip()]
            if sid not in activation:
                activation.insert(0, sid)
            spaced = sid.replace("-", " ")
            if spaced not in activation:
                activation.append(spaced)
            result[sid] = {
                "id": sid,
                "titulo": str(manifest.get("titulo") or sid),
                "descripcion": str(manifest.get("descripcion") or ""),
                "familia": family,
                "activacion": activation,
                "actos": acts,
                "momentos": moments,
            }
    if not result:
        for sid in _installed_ids(app_root):
            result[sid] = {
                "id": sid,
                "titulo": sid,
                "descripcion": "",
                "familia": "",
                "activacion": [sid, sid.replace("-", " ")],
                "actos": [],
                "momentos": ["implement"],
            }
    return result


def _match_installed_system(app_root: Path, text: str) -> tuple[str, str, float] | None:
    """Return `(system_id, reason, score)` if `text` clearly matches an installed system."""
    folded = _ascii_fold(text)
    if not folded.strip():
        return None
    text_tokens = {tok for tok in re.findall(r"[a-z0-9]{3,}", folded) if tok not in _STOPWORDS}
    best: tuple[float, str, str] | None = None
    for sid, meta in _installed_systems(app_root).items():
        # 1. Exact activation phrase match (highest confidence)
        for phrase in meta["activacion"]:
            p_fold = _ascii_fold(phrase).strip()
            if len(p_fold) >= 3 and re.search(rf"\b{re.escape(p_fold)}\b", folded):
                cand = (0.92, sid, f"frase de activación «{phrase}»")
                if best is None or cand[0] > best[0]:
                    best = cand
        # 2. Keyword overlap against id, title, activation, family
        sys_text = " ".join([sid.replace("-", " "), meta["titulo"], meta["familia"], *meta["activacion"]])
        sys_tokens = {tok for tok in re.findall(r"[a-z0-9]{3,}", _ascii_fold(sys_text)) if tok not in _STOPWORDS}
        overlap = text_tokens & sys_tokens
        if overlap:
            ratio = len(overlap) / max(1, min(len(text_tokens), len(sys_tokens)))
            score = 0.85 if len(overlap) >= 2 else (0.72 if ratio >= 0.5 else 0.0)
            if score > 0:
                cand = (score, sid, f"coincidencia con sistema instalado ({', '.join(sorted(overlap))})")
                if best is None or cand[0] > best[0]:
                    best = cand
    if best is None:
        return None
    return best[1], best[2], best[0]


def _installed_ids(app_root: Path) -> set[str]:
    try:
        import generate

        return {m["id"] for m in generate.installed_systems(Path(app_root))}
    except Exception:
        systems = Path(app_root) / ".uxyngraphar" / "sistemas-de-gobernanza"
        if not systems.is_dir():
            return set()
        return {p.name for p in systems.iterdir() if p.is_dir() and not p.name.startswith(".")}


def list_acts() -> list[str]:
    return sorted((wp.load_acts_config().get("acts") or {}).keys())


def _motor_dest(primary: str) -> dict[str, Any] | None:
    if primary in _MOTOR_IDS:
        mid, label, _ = _MOTOR_IDS[primary]
        return {"type": "motor", "id": mid, "label": label}
    if isinstance(primary, str) and primary.startswith("motor:"):
        mid = primary.split(":", 1)[1]
        return {"type": "motor", "id": mid, "label": f"motor-{mid}"}
    return None


def _motor_reason(primary: str) -> str:
    if primary in _MOTOR_IDS:
        return _MOTOR_IDS[primary][2]
    return f"núcleo motor ({primary})"


def classify(text: str, *, settings: dict | None = None) -> dict[str, Any]:
    """Classify a natural-language request into a canonical act (deterministic heuristics)."""
    raw = (text or "").strip()
    lowered = raw.lower()
    settings = settings or {}
    min_conf = float(settings.get("classify_min_confidence") or wp.load_acts_config().get("settings_defaults", {}).get("classify_min_confidence") or 0.55)
    threshold = int(settings.get("plan_file_threshold") or wp.load_acts_config().get("settings_defaults", {}).get("plan_file_threshold") or 5)
    scores: dict[str, float] = {}
    matched: dict[str, list[str]] = {}
    for act, weight, patterns in _CLASSIFY_RULES:
        hits = [p for p in patterns if re.search(p, lowered, re.IGNORECASE)]
        if hits:
            scores[act] = max(scores.get(act, 0.0), weight)
            matched[act] = hits
    # Multi-file / multi-module hints push toward planificar
    file_mentions = len(re.findall(r"\b[\w./-]+\.(py|ts|tsx|js|md|json|yml|yaml)\b", lowered))
    if file_mentions >= threshold or re.search(r"\b(varios|m[uú]ltiples)\s+(archivos|m[oó]dulos)\b", lowered):
        scores["planificar"] = max(scores.get("planificar", 0.0), 0.88)
        matched.setdefault("planificar", []).append("umbral-archivos")
    dudas: list[str] = []
    if not scores:
        return {
            "acto": None,
            "confianza": 0.0,
            "ambiguo": True,
            "dudas": ["No se pudo clasificar el pedido; hace falta clarificación (PRE) o que la persona indique el acto."],
            "candidatos": [],
            "texto": raw,
        }
    ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
    best_act, best = ranked[0]
    runners = [a for a, s in ranked[1:3] if best - s < 0.12]
    if runners:
        dudas.append(f"Candidatos cercanos: {', '.join(runners)}")
    ambiguo = best < min_conf or bool(runners)
    if ambiguo and best < min_conf:
        dudas.append(f"Confianza {best:.2f} bajo el mínimo {min_conf:.2f}")
    return {
        "acto": best_act,
        "confianza": round(best, 3),
        "ambiguo": ambiguo,
        "dudas": dudas,
        "candidatos": [{"acto": a, "confianza": round(s, 3), "patrones": matched.get(a, [])} for a, s in ranked[:5]],
        "texto": raw,
    }


def route(app_root: Path, act: str) -> dict[str, Any]:
    """Return layer-1 destination and layer-2 systems for `act` given installed systems."""
    act = (act or "").strip()
    cfg = wp.load_acts_config()
    acts = cfg.get("acts") or {}
    if act not in acts:
        known = ", ".join(list_acts())
        raise ValueError(f"Acto desconocido: {act}. Actos: {known}")

    installed_meta = _installed_systems(app_root)
    installed = set(installed_meta.keys())
    entry = acts[act]
    primary = entry.get("primary")
    kind = entry.get("kind") or "system"
    fallback = entry.get("fallback")
    used_fallback = False
    reason = ""

    # Sistemas propios/instalados que declaran explícitamente este acto en
    # `sistema.uxyn.json` (`enrutamiento.actos`) reciben prioridad cuando el
    # acto espera un sistema o no tiene destino motor fijo.
    declared_handlers = [sid for sid, meta in installed_meta.items() if act in (meta.get("actos") or [])]

    destination: dict[str, Any]
    if declared_handlers and kind == "system":
        handler_id = declared_handlers[0]
        destination = {"type": "system", "id": handler_id, "label": handler_id}
        reason = f"sistema instalado declara el acto «{act}»: {handler_id}"
    elif kind == "exception" or primary is None:
        destination = {"type": "exception", "id": None, "label": "documented-read-only"}
        reason = "consulta de solo lectura; cero ediciones"
    elif kind == "motor" or (isinstance(primary, str) and primary.startswith("motor:")):
        destination = _motor_dest(str(primary)) or {"type": "motor", "id": "unknown", "label": str(primary)}
        reason = _motor_reason(str(primary))
    elif primary in installed:
        destination = {"type": "system", "id": primary, "label": primary}
        reason = f"sistema instalado: {primary}"
    else:
        used_fallback = True
        destination, reason = _resolve_fallback(fallback, installed, str(primary))

    moments = []
    for moment_id in entry.get("moments") or []:
        moment = (cfg.get("moments") or {}).get(moment_id) or {}
        canonical = [s for s in (moment.get("systems") or []) if s in installed]
        dynamic = [
            sid for sid, meta in installed_meta.items()
            if moment_id in (meta.get("momentos") or []) and sid not in canonical
        ]
        systems = canonical + dynamic
        motor = list(moment.get("motor") or [])
        moments.append({
            "id": moment_id,
            "label": moment.get("label") or moment_id,
            "systems": systems,
            "motor": motor,
            "note": moment.get("note") or "",
        })

    return {
        "acto": act,
        "when": entry.get("when") or "",
        "destino": destination,
        "fallback_usado": used_fallback,
        "motivo": reason,
        "momentos": moments,
        "instalados": sorted(installed),
        "obsoletos_como_sistema": list(cfg.get("obsolete_system_ids") or []),
    }


def classify_and_route(app_root: Path, text: str, *, force: bool = False) -> dict[str, Any]:
    """Classify natural language then route (or flag clarification)."""
    settings = wp.load_settings(app_root)
    classification = classify(text, settings=settings)
    open_pre: list[str] = []
    try:
        from . import clarify

        open_pre = [q["id"] for q in clarify.list_questions(app_root, only_open=True)]
    except Exception:
        pass
    if open_pre and not force:
        return {
            "clasificacion": classification,
            "requiere_clarificacion": True,
            "ruta": None,
            "pre_abiertas": open_pre,
            "siguiente": "resolver PRE abiertas antes de planificar/ejecutar (o autorizar --force)",
        }
    matched_system = _match_installed_system(app_root, text)
    if (classification.get("ambiguo") or not classification.get("acto")) and matched_system:
        sys_id, sys_reason, sys_score = matched_system
        meta = _installed_systems(app_root).get(sys_id, {})
        declared_acts = meta.get("actos") or []
        chosen_act = classification.get("acto") or (declared_acts[0] if declared_acts and declared_acts[0] in (wp.load_acts_config().get("acts") or {}) else "auditar")
        classification = {
            **classification,
            "acto": chosen_act,
            "confianza": round(max(float(classification.get("confianza") or 0.0), sys_score), 3),
            "ambiguo": False,
            "dudas": [],
            "sistema_coincidente": sys_id,
        }
        routed = route(app_root, chosen_act)
        routed = {
            **routed,
            "destino": {"type": "system", "id": sys_id, "label": sys_id},
            "fallback_usado": False,
            "motivo": f"sistema instalado «{sys_id}»: {sys_reason}",
        }
        return {
            "clasificacion": classification,
            "requiere_clarificacion": False,
            "ruta": routed,
            "pre_abiertas": open_pre,
            "siguiente": f"seguir destino system:{sys_id}",
        }
    if classification.get("ambiguo") or not classification.get("acto"):
        return {
            "clasificacion": classification,
            "requiere_clarificacion": True,
            "ruta": None,
            "pre_abiertas": open_pre,
            "siguiente": "abrir PRE o pedir acto explícito a la persona",
        }
    routed = route(app_root, classification["acto"])
    # Si además coincide directamente con un sistema instalado y el destino era
    # un fallback o no enrutado (o la frase menciona explícitamente el sistema),
    # enruta a ese sistema instalado.
    if matched_system and (
        routed["destino"].get("type") == "unrouted"
        or routed.get("fallback_usado")
        or matched_system[2] >= 0.9
    ):
        sys_id, sys_reason, _ = matched_system
        routed = {
            **routed,
            "destino": {"type": "system", "id": sys_id, "label": sys_id},
            "fallback_usado": False,
            "motivo": f"sistema instalado «{sys_id}»: {sys_reason}",
        }
    # Tool act: try to match a HER card
    if classification["acto"] == "usar-herramienta":
        try:
            from . import authorized_tools

            her = authorized_tools.match_request(app_root, text)
            if her:
                routed = dict(routed)
                routed["her"] = her
        except Exception:
            pass
    return {
        "clasificacion": classification,
        "requiere_clarificacion": False,
        "ruta": routed,
        "pre_abiertas": open_pre,
        "siguiente": f"seguir destino {routed['destino'].get('type')}:{routed['destino'].get('id') or routed['destino'].get('label')}",
    }


def _resolve_fallback(fallback: Any, installed: set[str], missing_primary: str) -> tuple[dict, str]:
    motor = _motor_dest(str(fallback)) if isinstance(fallback, str) else None
    if motor:
        return motor, f"{missing_primary} no instalado; fallback {fallback}"
    if isinstance(fallback, str) and fallback in installed:
        return (
            {"type": "system", "id": fallback, "label": fallback},
            f"{missing_primary} no instalado; fallback {fallback}",
        )
    if isinstance(fallback, str) and fallback in (wp.load_acts_config().get("acts") or {}):
        nested = (wp.load_acts_config().get("acts") or {}).get(fallback) or {}
        primary = nested.get("primary")
        motor2 = _motor_dest(str(primary)) if primary else None
        if nested.get("kind") == "motor" or motor2:
            return motor2 or {"type": "motor", "id": "planner", "label": "motor-planner"}, (
                f"{missing_primary} no instalado; acto fallback {fallback} → {primary}"
            )
        if primary in installed:
            return (
                {"type": "system", "id": primary, "label": primary},
                f"{missing_primary} no instalado; acto fallback {fallback} → {primary}",
            )
    return (
        {"type": "unrouted", "id": None, "label": "ask-human"},
        f"{missing_primary} no instalado y sin fallback usable; preguntar a la persona",
    )


def build_map(app_root: Path) -> dict[str, Any]:
    routes = [route(app_root, act) for act in list_acts()]
    return {
        "proyecto": str(Path(app_root).resolve()),
        "actos": routes,
        "instalados": sorted(_installed_ids(app_root)),
    }


def render_map_markdown(data: dict[str, Any]) -> str:
    lines = [
        "# Mapa de vínculos (núcleo motor)",
        "",
        f"Proyecto: `{data.get('proyecto', '')}`",
        "",
        "Generado por `uxyngraphar vinculador mapa`. No editar a mano.",
        "",
        "## Instalados",
        "",
    ]
    installed = data.get("instalados") or []
    lines.append(", ".join(f"`{s}`" for s in installed) if installed else "(ninguno)")
    lines += ["", "## Capa 1 — actos", ""]
    lines.append("| Acto | Destino | Motivo |")
    lines.append("|---|---|---|")
    for item in data.get("actos") or []:
        dest = item.get("destino") or {}
        label = dest.get("id") or dest.get("label") or "—"
        kind = dest.get("type") or "?"
        lines.append(
            f"| `{item.get('acto')}` | `{kind}:{label}` | {item.get('motivo', '')} |"
        )
    lines += ["", "## Capa 2 — momentos (sistemas presentes)", ""]
    seen: set[str] = set()
    for item in data.get("actos") or []:
        for moment in item.get("momentos") or []:
            mid = moment.get("id")
            if mid in seen:
                continue
            seen.add(mid)
            systems = ", ".join(f"`{s}`" for s in (moment.get("systems") or [])) or "—"
            motor = ", ".join(f"`motor:{m}`" for m in (moment.get("motor") or [])) or "—"
            lines.append(f"- **{moment.get('label')}** (`{mid}`): {systems}; motor: {motor}")
    lines.append("")
    return "\n".join(lines)


def write_map(app_root: Path) -> Path:
    wp.ensure_layout(app_root)
    data = build_map(app_root)
    path = wp.map_path(app_root)
    path.write_text(render_map_markdown(data), encoding="utf-8")
    return path


# Spanish facade aliases
ruta, mapa, mapa_escribir, clasificar = route, build_map, write_map, classify
listar_actos = list_acts
