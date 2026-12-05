"""Implemented gate: verifies whether a governance system has real operational depth vs. a skeleton.

Format validation (`specification.validate_system`) checks protocol compliance; this gate checks
whether content is sufficient for agents to work reliably (`ESPECIFICACION.md`, Core Implemented).
`evaluate(folder)` -> `{"implementado": bool, "errores": [...], "avisos": [...], "metricas": {...}}`.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

import specification as spec

base = spec.base

PLACEHOLDER_PATTERN = re.compile(r"\{\{[^}\n]*\}\}|\bTODO\b|\bFIXME\b|\b[Pp]or definir\b|\b[Ll]orem ipsum\b")
RULE_PATTERN = re.compile(r"^\s*\d+\.\s+\S", re.M)
BULLET_PATTERN = re.compile(r"^\s*(?:[-*]|\d+\.)\s+\S", re.M)
OTHER_SYSTEM_PATTERN = re.compile(r"sistemas-de-gobernanza/([a-z0-9]+(?:-[a-z0-9]+)*)")
MIN_PROBLEMS, MAX_PROBLEMS = 1, 5
MIN_OUT_OF_SCOPE, MIN_ACTIVATION = 2, 2
MIN_RULES, MIN_STOP_CASES = 5, 3
MIN_REMEMBER, MIN_DO_NOT_REMEMBER = 2, 2
MIN_STEPS, WARN_STEPS = 2, 3
MIN_ROLE_CHARS = 100
MIN_SECTION_CHARS = 40
WARN_CORE_BYTES = 9000
WARN_PHASES, WARN_SKILLS = 3, 2
SYSTEM_SECTIONS = (
    ("Qué resuelve", ("que resuelve",)),
    ("Problemas que cubre", ("problemas",)),
    ("Fuera de alcance", ("fuera de alcance",)),
    ("Cuándo usarlo", ("cuando usarlo",)),
    ("Cuándo no usarlo", ("cuando no usarlo",)),
    ("Entradas y salidas", ("entradas y salidas",)),
    ("Sistemas complementarios", ("sistemas complementarios", "complementarios")),
)
PLACEHOLDER_DIRS = ("proceso/", "skills/", "ejemplos/")
PLACEHOLDER_ROOTS = (*base.NUCLEO, "CHANGELOG.md", "HERRAMIENTAS.md", "COMPONENTES.md")


def normalize_heading(text: str) -> str:
    cleaned = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", cleaned)).strip()


def parse_sections(text: str, level: str = "## ") -> dict[str, str]:
    """Return `{normalized_heading: content}` for sections at `level`."""
    result: dict[str, str] = {}
    current: str | None = None
    lines: list[str] = []
    for line in text.splitlines():
        if line.startswith("# ") or line.startswith(level) and not line.startswith(level + "#"):
            if current is not None:
                result[current] = "\n".join(lines).strip()
            current = normalize_heading(line.lstrip("#")) if line.startswith(level) else None
            lines = []
        elif current is not None:
            lines.append(line)
    if current is not None:
        result[current] = "\n".join(lines).strip()
    return result


def _find_section(secs: dict[str, str], prefixes: tuple[str, ...]) -> str | None:
    for heading, content in secs.items():
        if any(heading.startswith(prefix) for prefix in prefixes):
            if prefixes == ("cuando usarlo",) and heading.startswith("cuando no"):
                continue
            return content
    return None


def extract_intro(text: str) -> str:
    """Return text between the `# ...` title and the first `## ...` section."""
    parts = []
    seen_title = False
    for line in text.splitlines():
        if line.startswith("# ") and not seen_title:
            seen_title = True
            continue
        if line.startswith("## "):
            break
        if seen_title:
            parts.append(line)
    return "\n".join(parts).strip()


def _content_len(text: str | None) -> int:
    return len(re.sub(r"\s+", " ", text or "").strip())


def _safe_read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def _read_text_files(folder: Path) -> dict[str, str]:
    texts = {}
    for rel_path in base.archivos_del_sistema(folder):
        if rel_path.startswith(spec.SHARED_DEST + "/") or rel_path == base.INTEGRIDAD:
            continue
        data = (folder / rel_path).read_bytes()
        if b"\x00" in data:
            continue
        try:
            texts[rel_path] = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
    return texts


def _phase_files(folder: Path, manifest: dict) -> list[Path]:
    order = [phase for phase in (manifest.get("proceso") or []) if isinstance(phase, str)]
    process_dir = folder / "proceso"
    if not process_dir.is_dir():
        return []
    all_files = sorted(p for p in process_dir.glob("*.md") if p.name.lower() != "readme.md")
    by_name = {p.stem: p for p in all_files}
    return [by_name[phase] for phase in order if phase in by_name] + [p for p in all_files if p.stem not in order]


def evaluate(folder: Path) -> dict:
    folder = Path(folder)
    errors: list[str] = []
    warnings: list[str] = []
    try:
        manifest = base.leer_manifiesto(folder)
    except (OSError, ValueError) as exc:
        return {"implementado": False, "errores": [f"{base.MANIFIESTO}: {exc}"], "avisos": [], "metricas": {}}
    system_id = str(manifest.get("id") or folder.name)
    texts = _read_text_files(folder)

    # sistema.uxyn.json
    scope = manifest.get("alcance") if isinstance(manifest.get("alcance"), dict) else {}
    problems = [p for p in (scope.get("problemas") or []) if isinstance(p, dict)]
    out_of_scope = [f for f in (scope.get("fuera_de_alcance") or []) if isinstance(f, dict)]
    activation = [a for a in (manifest.get("activacion") or []) if isinstance(a, str) and a.strip()]
    if len(problems) < MIN_PROBLEMS:
        errors.append("sistema.uxyn.json: declara al menos un problema en «alcance.problemas»")
    if len(problems) > MAX_PROBLEMS:
        warnings.append(f"sistema.uxyn.json: {len(problems)} problemas (más de {MAX_PROBLEMS}); conviene dividirlo en sistemas más específicos unidos por un flujo")
    if len(out_of_scope) < MIN_OUT_OF_SCOPE:
        errors.append(f"sistema.uxyn.json: «alcance.fuera_de_alcance» necesita al menos {MIN_OUT_OF_SCOPE} temas, cada uno con «derivar_a» (el sistema al que se deriva, o null si no lo cubre nadie)")
    elif any("derivar_a" not in f or not str(f.get("tema") or "").strip() for f in out_of_scope):
        errors.append("sistema.uxyn.json: cada tema de «fuera_de_alcance» lleva «tema» y «derivar_a»")
    if len(activation) < MIN_ACTIVATION:
        errors.append(f"sistema.uxyn.json: «activacion» necesita al menos {MIN_ACTIVATION} frases con las que una persona lo pide")
    if not manifest.get("verificaciones"):
        errors.append("sistema.uxyn.json: sin «verificaciones»")

    # Placeholders
    for rel_path, content in texts.items():
        if rel_path in PLACEHOLDER_ROOTS or rel_path.startswith(PLACEHOLDER_DIRS):
            cleaned = content
            if rel_path in (base.ENTRADA, base.PERMISOS):
                cleaned = re.sub(r"<!-- uxyngraphar:\w+:inicio -->.*?<!-- uxyngraphar:\w+:fin -->", "", content, flags=re.S)
            found = sorted({match.group(0) for match in PLACEHOLDER_PATTERN.finditer(cleaned)})
            if found:
                errors.append(f"{rel_path}: texto sin rellenar ({', '.join(found[:3])})")

    # sistema.uxyn.md
    system_text = texts.get(base.DESCRIPCION, "")
    secs = parse_sections(system_text)
    role = _find_section(secs, ("rol del agente", "rol", "identidad"))
    if _content_len(role) < MIN_SECTION_CHARS and _content_len(extract_intro(system_text)) < MIN_ROLE_CHARS:
        errors.append("sistema.uxyn.md: falta «## Rol del agente» (quién es el agente con este sistema, de qué responde y cómo trabaja) o una introducción que lo diga")
    for name, prefixes in SYSTEM_SECTIONS:
        section = _find_section(secs, prefixes)
        if section is None:
            errors.append(f"sistema.uxyn.md: falta la sección «## {name}»")
        elif _content_len(section) < (10 if name == "Sistemas complementarios" else MIN_SECTION_CHARS):
            errors.append(f"sistema.uxyn.md: «## {name}» está casi vacía")
    for problem in problems:
        if problem.get("id") and f"`{problem['id']}`" not in system_text and str(problem["id"]) not in system_text:
            errors.append(f"sistema.uxyn.md: el problema «{problem['id']}» no se explica en «Problemas que cubre»")

    # limites.uxyn.md
    limits_text = texts.get(base.LIMITES, "")
    stop_section = _find_section(parse_sections(limits_text), ("cuando detenerse", "detente", "cuando parar"))
    rules_text = limits_text.split("## ", 1)[0] if stop_section is not None else limits_text
    rule_count = len(RULE_PATTERN.findall(rules_text))
    stop_count = len(BULLET_PATTERN.findall(stop_section or ""))
    if rule_count < MIN_RULES:
        errors.append(f"limites.uxyn.md: {rule_count} reglas numeradas; hacen falta al menos {MIN_RULES} comprobables, cada una con cómo cumplirla")
    if stop_count < MIN_STOP_CASES:
        errors.append(f"limites.uxyn.md: «## Cuándo detenerse y preguntar» necesita al menos {MIN_STOP_CASES} casos ({stop_count})")

    # permisos.uxyn.md
    perms_text = texts.get(base.PERMISOS, "")
    if "<!-- uxyngraphar:permisos:inicio -->" not in perms_text:
        errors.append("permisos.uxyn.md: falta el bloque generado (uxyngraphar indice-sistema)")
    why_section = _find_section(parse_sections(perms_text), ("por que",))
    if _content_len(why_section) < 20:
        warnings.append("permisos.uxyn.md: «## Por qué» explica por qué cada acción o ruta queda para la persona")

    # memorias.uxyn.md
    mem_secs = parse_sections(texts.get(base.MEMORIAS, ""))
    remember_count = len(BULLET_PATTERN.findall(_find_section(mem_secs, ("que recordar",)) or ""))
    do_not_remember_count = len(BULLET_PATTERN.findall(_find_section(mem_secs, ("que no recordar",)) or ""))
    if remember_count < MIN_REMEMBER:
        errors.append(f"memorias.uxyn.md: «## Qué recordar» necesita al menos {MIN_REMEMBER} puntos ({remember_count})")
    if do_not_remember_count < MIN_DO_NOT_REMEMBER:
        errors.append(f"memorias.uxyn.md: «## Qué no recordar» necesita al menos {MIN_DO_NOT_REMEMBER} puntos ({do_not_remember_count})")

    # readme.uxyn.md author section
    readme_text = re.sub(r"<!-- uxyngraphar:entrada:inicio -->.*?<!-- uxyngraphar:entrada:fin -->", "", texts.get(base.ENTRADA, ""), flags=re.S)
    if _content_len("\n".join(line for line in readme_text.splitlines() if not line.startswith("# "))) < MIN_SECTION_CHARS:
        warnings.append("readme.uxyn.md: añade la parte del autor (qué es, cómo se pide y un ejemplo de instrucción) además del bloque generado")

    # Minimum operable set
    declared_pieces = set(manifest.get("piezas") or [])
    phases = _phase_files(folder, manifest) if "proceso" in declared_pieces else []
    if not phases:
        errors.append("proceso: hace falta al menos una fase (proceso/<fase>.md con Objetivo, Pasos y Criterio de salida)")
    covered: set[str] = set()
    for phase_file in phases:
        rel_path = f"proceso/{phase_file.name}"
        content = texts.get(rel_path, "")
        phase_secs = parse_sections(content)
        for name, prefix in (("Objetivo", "objetivo"), ("Pasos", "pasos"), ("Criterio de salida", "criterio de salida")):
            if _find_section(phase_secs, (prefix,)) is None:
                errors.append(f"{rel_path}: falta «## {name}»")
        steps_count = len(RULE_PATTERN.findall(_find_section(phase_secs, ("pasos",)) or ""))
        if _find_section(phase_secs, ("pasos",)) is not None and steps_count < MIN_STEPS:
            errors.append(f"{rel_path}: «## Pasos» tiene {steps_count}; hacen falta al menos {MIN_STEPS} verificables")
        elif _find_section(phase_secs, ("pasos",)) is not None and steps_count < WARN_STEPS:
            warnings.append(f"{rel_path}: «## Pasos» tiene {steps_count}; lo habitual son {WARN_STEPS} o más")
        fm, _ = base.leer_frontmatter(content)
        if isinstance(fm.get("resuelve"), list):
            covered |= {str(item) for item in fm["resuelve"]}
    skills = sorted(p for p in (folder / "skills").glob("*/SKILL.md")) if "skills" in declared_pieces else []
    skills = [p for p in skills if _content_len(_safe_read(p)) >= MIN_SECTION_CHARS]
    if not skills:
        errors.append("skills: hace falta al menos una skill (skills/<nombre>/SKILL.md)")
    examples = [r for r in texts if r.startswith("ejemplos/") and _content_len(texts[r]) >= MIN_SECTION_CHARS]
    if "ejemplos" not in declared_pieces or not examples:
        errors.append("ejemplos: hace falta al menos un ejemplo real (ejemplos/<caso>.md)")
    if "cambios" not in declared_pieces or "CHANGELOG.md" not in texts:
        errors.append("cambios: falta CHANGELOG.md (pieza «cambios»)")
    own_scripts = sorted((folder / "scripts").glob("*.py")) if (folder / "scripts").is_dir() else []
    if own_scripts:
        if "herramientas" not in declared_pieces:
            errors.append("herramientas: tiene scripts propios; HERRAMIENTAS.md dice para qué sirve cada uno")
        if "pruebas" not in declared_pieces or not list((folder / "pruebas").glob("test_*.py")):
            errors.append("pruebas: tiene scripts propios; hacen falta pruebas (pruebas/test_<tema>.py)")
    ops_text = " ".join(texts.get(r, "") for r in texts if r.startswith(("proceso/", "skills/")))
    for problem in problems:
        prob_id = str(problem.get("id") or "")
        if prob_id and phases and prob_id not in covered and prob_id not in ops_text:
            errors.append(f"proceso: ninguna fase ni skill cubre el problema «{prob_id}» (añádelo a «resuelve» de la fase que lo resuelve)")

    # Decoupling
    for rel_path, content in texts.items():
        if rel_path.startswith(("ejemplos/", "referencia/", "plantillas/", "andamiaje/")):
            continue
        others = sorted({match for match in OTHER_SYSTEM_PATTERN.findall(content) if match not in (system_id, "id")})
        if others:
            errors.append(f"{rel_path}: cita archivos de otro sistema ({', '.join(others[:3])}); los sistemas solo se combinan con flujos")

    # Extensions
    import pieces as structure
    if base.extensiones_en_lista(manifest.get("extensiones")):
        errors.append(f"sistema.uxyn.json: «extensiones» es una lista; para publicar debe ser un objeto {{\"carpeta\": \"para qué sirve\"}}, p. ej. {base.ejemplo_extensiones(manifest.get('extensiones'))} («uxyngraphar indice-sistema {system_id}» la convierte). Tus carpetas no se tocan")
    for name in structure.sin_declarar(folder, manifest):
        errors.append(f"{name}: {structure.AVISO_SIN_DECLARAR}; para publicar, declárala (botón «Declarar como extensión» o «uxyngraphar extension {system_id} declarar {name} \"para qué sirve\"»). Nunca hace falta borrarla")
    provisional = sorted(k.strip("/") for k, v in base.extensiones_declaradas(manifest).items() if v == base.EXTENSION_PROVISIONAL)
    if provisional:
        warnings.append(f"extensiones: {', '.join(provisional)} con la frase provisional; escribe para qué sirve cada una")

    # Quality warnings
    core_bytes = sum(len(texts.get(name, "").encode("utf-8")) for name in base.NUCLEO)
    if core_bytes < WARN_CORE_BYTES:
        warnings.append(f"núcleo: {core_bytes} bytes; los sistemas de referencia rondan 9–18 KB (¿falta profundidad?)")
    if phases and len(phases) < WARN_PHASES:
        warnings.append(f"proceso: {len(phases)} fase(s); lo habitual son {WARN_PHASES} o más")
    if skills and len(skills) < WARN_SKILLS:
        warnings.append(f"skills: {len(skills)} skill; lo habitual son {WARN_SKILLS} o más")

    metrics = {
        "nucleo_bytes": core_bytes, "problemas": len(problems), "fuera_de_alcance": len(out_of_scope),
        "activacion": len(activation), "reglas": rule_count, "detenerse": stop_count, "recordar": remember_count,
        "no_recordar": do_not_remember_count, "fases": len(phases), "skills": len(skills),
        "ejemplos": len(examples), "archivos": len(texts),
    }
    return {"implementado": not errors, "errores": errors, "avisos": warnings, "metricas": metrics}


def summary(report: dict) -> str:
    if report["implementado"]:
        return "Implementado ✓"
    return f"No implementado: {len(report['errores'])} pendiente(s)"


# 1.x compatibility aliases
esp = spec
MARCADOR, REGLA, VINETA, OTRO_SISTEMA = PLACEHOLDER_PATTERN, RULE_PATTERN, BULLET_PATTERN, OTHER_SYSTEM_PATTERN
normalizar, secciones, introduccion, evaluar, resumen = normalize_heading, parse_sections, extract_intro, evaluate, summary

if __name__ == "__main__":  # pragma: no cover - manual helper
    import sys
    print(json.dumps(evaluate(Path(sys.argv[1])), ensure_ascii=False, indent=2))
