"""Standard piece validators: one per piece, registered in `VALIDATORS`.

Each validator receives `(system_folder, manifest)` and returns `(errors, warnings)`. Runs only
when the piece is declared under `piezas`.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path

import specification as spec

base = spec.base
ValidationResult = tuple[list[str], list[str]]

from .pieces_validation import (  # noqa: E402, F401
    AVISO_SIN_DECLARAR,
    COMUNES,
    MARCADOR,
    MAX_PROBLEMAS,
    RECOMENDADAS,
    _check_placeholders,
    _check_title,
    _faltan_secciones,
    _marcadores,
    _missing_sections,
    _titulo,
    completitud,
    declared_skills,
    especializacion,
    heading_sections,
    leer,
    limites_y_permisos,
    nucleo,
    read_text,
    secciones,
    sin_declarar,
    skills_declaradas,
    validar,
)

PHASE_SECTIONS = ("Objetivo", "Pasos", "Criterio de salida")
SKILL_SECTIONS = ("Cuándo usarla", "Pasos")
RECOMMENDED_SKILL_SECTIONS = ("Cuándo no usarla", "Entradas", "Validación", "Resultado")
RISK_CURL_PIPE = re.compile(r"curl\s+[^\n]*\|\s*(?:ba)?sh|wget\s+[^\n]*\|\s*(?:ba)?sh", re.I)
RISK_LITERAL_SECRET = re.compile(
    r"(?:api[_-]?key|secret|password|passwd|token)\s*[:=]\s*['\"]?[A-Za-z0-9_\-/+=]{12,}",
    re.I,
)
RISK_PEM = re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")


def _markdown_files(folder: Path, rel_path: str) -> list[Path]:
    return sorted(path for path in (folder / rel_path).rglob("*.md") if path.is_file())


def _check_problem_refs(rel_path: str, values, known_problems: set[str]) -> list[str]:
    if values in (None, ""):
        return []
    if not isinstance(values, list):
        return [f"{rel_path}: «resuelve» es una lista de ids de alcance.problemas"]
    return [f"{rel_path}: «resuelve» cita «{val}», que no está en alcance.problemas" for val in values if val not in known_problems]


def validate_process(folder: Path, manifest: dict) -> ValidationResult:
    errors: list[str] = []
    warnings: list[str] = []
    phases = manifest.get("proceso") or []
    known_problems = base.ids_problemas(manifest)
    available_skills = set(declared_skills(folder)) if "skills" in (manifest.get("piezas") or []) else set()
    for phase in phases:
        rel_path = f"proceso/{phase}.md"
        if not (folder / rel_path).is_file():
            errors.append(f"{rel_path}: la fase está en «proceso» pero falta su archivo")
            continue
        text = read_text(folder / rel_path)
        frontmatter, body = base.leer_frontmatter(text)
        if frontmatter.get("fase") != phase:
            errors.append(f"{rel_path}: el frontmatter dice «fase: {frontmatter.get('fase')}», debe ser «{phase}»")
        errors += _check_title(rel_path, body) + _missing_sections(rel_path, body, PHASE_SECTIONS)
        errors += _check_problem_refs(rel_path, frontmatter.get("resuelve"), known_problems)
        referenced = frontmatter.get("skills") or []
        if not isinstance(referenced, list):
            errors.append(f"{rel_path}: «skills» es una lista de nombres de skills/")
        else:
            errors += [
                f"{rel_path}: cita la skill «{skill}», que no existe en skills/"
                for skill in referenced if skill not in available_skills
            ]
        warnings += _check_placeholders(rel_path, body)
    extra = sorted(path.stem for path in (folder / "proceso").glob("*.md") if path.stem not in phases)
    errors += [f"proceso/{name}.md: no está en «proceso» del manifiesto (añádelo o bórralo)" for name in extra]
    return errors, warnings


def _skill_quality_warnings(rel_path: str, frontmatter: dict, body: str, full_text: str) -> list[str]:
    """Non-blocking quality warnings for skills: recommended sections and obvious safety risks."""
    warnings: list[str] = []
    present = heading_sections(body)
    for section in RECOMMENDED_SKILL_SECTIONS:
        if section not in present:
            warnings.append(f"{rel_path}: falta la sección recomendada «## {section}»")
    desc = frontmatter.get("description") if isinstance(frontmatter.get("description"), str) else ""
    if desc and len(desc.strip()) < 24:
        warnings.append(f"{rel_path}: «description» muy corta (di qué hace y cuándo usarla)")
    if RISK_CURL_PIPE.search(full_text):
        warnings.append(f"{rel_path}: indicio de descarga piped a shell (curl|sh / wget|sh); documenta el pin o elimínalo")
    if RISK_LITERAL_SECRET.search(full_text) or RISK_PEM.search(full_text):
        warnings.append(f"{rel_path}: indicio de secreto o clave literal; usa variables o datos de prueba marcados")
    return warnings


def validate_skills(folder: Path, manifest: dict) -> ValidationResult:
    errors: list[str] = []
    warnings: list[str] = []
    known_problems = base.ids_problemas(manifest)
    skills_root = folder / "skills"
    skill_dirs = [entry for entry in sorted(skills_root.iterdir()) if entry.is_dir() and not base.IGNORAR.search(entry.name)]
    if not skill_dirs:
        errors.append("skills/: al menos una skill (skills/<nombre>/SKILL.md)")
    for entry_dir in skill_dirs:
        rel_path = f"skills/{entry_dir.name}/SKILL.md"
        if not base.ID_VALIDO.match(entry_dir.name):
            errors.append(f"skills/{entry_dir.name}: nombre kebab-case")
        if not (entry_dir / "SKILL.md").is_file():
            errors.append(f"{rel_path}: falta")
            continue
        text = read_text(entry_dir / "SKILL.md")
        frontmatter, body = base.leer_frontmatter(text)
        if frontmatter.get("name") != entry_dir.name:
            errors.append(f"{rel_path}: «name» debe ser «{entry_dir.name}»")
        if not isinstance(frontmatter.get("description"), str) or not frontmatter["description"].strip():
            errors.append(f"{rel_path}: «description» obligatoria (qué hace y cuándo usarla)")
        errors += _check_title(rel_path, body) + _missing_sections(rel_path, body, SKILL_SECTIONS)
        if not frontmatter.get("resuelve"):
            warnings.append(f"{rel_path}: sin «resuelve» (¿qué problema del alcance atiende?)")
        errors += _check_problem_refs(rel_path, frontmatter.get("resuelve"), known_problems)
        warnings += _skill_quality_warnings(rel_path, frontmatter, body, text)
        warnings += _check_placeholders(rel_path, text)
    for loose_file in sorted(path for path in skills_root.iterdir() if path.is_file()):
        errors.append(f"skills/{loose_file.name}: en skills/ solo van carpetas skills/<nombre>/")
    return errors, warnings


def validate_components(folder: Path, manifest: dict) -> ValidationResult:
    del manifest
    text = read_text(folder / "COMPONENTES.md")
    errors = _check_title("COMPONENTES.md", text, "Componentes")
    if not heading_sections(text):
        errors.append("COMPONENTES.md: una sección «## <componente>» por componente")
    return errors, _check_placeholders("COMPONENTES.md", text)


def is_tool_script(script: Path) -> bool:
    return "__main__" in read_text(script)


def validate_tools(folder: Path, manifest: dict) -> ValidationResult:
    del manifest
    text = read_text(folder / "HERRAMIENTAS.md")
    warnings = _check_placeholders("HERRAMIENTAS.md", text)
    for script in sorted((folder / base.SCRIPTS).glob("*.py")):
        if is_tool_script(script) and script.name not in text:
            warnings.append(f"HERRAMIENTAS.md: no documenta scripts/{script.name}")
    return _check_title("HERRAMIENTAS.md", text, "Herramientas"), warnings


def validate_scaffolding(folder: Path, manifest: dict) -> ValidationResult:
    errors: list[str] = []
    declared = set(manifest.get("andamiaje") or {})
    scaff_root = folder / "andamiaje"
    present = {entry.name for entry in scaff_root.iterdir() if entry.is_dir()}
    for variant in sorted(declared - present):
        errors.append(f"andamiaje/{variant}/: la variante está en el manifiesto pero falta su carpeta")
    for variant in sorted(present - declared):
        errors.append(f"andamiaje/{variant}/: carpeta sin variante en «andamiaje» del manifiesto")
    for variant in sorted(declared & present):
        if not any(path.is_file() for path in (scaff_root / variant).rglob("*")):
            errors.append(f"andamiaje/{variant}/: vacía")
    for path in sorted(scaff_root.rglob("*")):
        if path.is_file() and path.suffix not in (".md", ".plantilla") and not base.IGNORAR.search(path.as_posix()):
            errors.append(
                f"{path.relative_to(folder).as_posix()}: los archivos del andamiaje que no son .md llevan el sufijo "
                "«.plantilla» (el typecheck y los linters del proyecto los tomarían por código)"
            )
    return errors, []


def _markdown_folder_validator(folder_name: str) -> Callable[[Path, dict], ValidationResult]:
    def _validate(folder: Path, manifest: dict) -> ValidationResult:
        del manifest
        files = _markdown_files(folder, folder_name)
        if not files:
            return [f"{folder_name}/: al menos un archivo .md"], []
        warnings: list[str] = []
        if folder_name != "plantillas":
            for path in files:
                warnings += _check_placeholders(path.relative_to(folder).as_posix(), read_text(path))
        return [], warnings
    return _validate


def validate_tests(folder: Path, manifest: dict) -> ValidationResult:
    del manifest
    if not list((folder / "pruebas").glob("test_*.py")):
        return ["pruebas/: al menos un test_*.py (unittest, solo librería estándar)"], []
    return [], []


def validate_changelog(folder: Path, manifest: dict) -> ValidationResult:
    text = read_text(folder / "CHANGELOG.md")
    warnings = [] if f"## {manifest.get('version')}" in text else [f"CHANGELOG.md: sin entrada «## {manifest.get('version')}»"]
    return _check_title("CHANGELOG.md", text, "Cambios"), warnings + _check_placeholders("CHANGELOG.md", text)


VALIDATORS: dict[str, Callable[[Path, dict], ValidationResult]] = {
    "proceso": validate_process,
    "skills": validate_skills,
    "componentes": validate_components,
    "herramientas": validate_tools,
    "andamiaje": validate_scaffolding,
    "plantillas": _markdown_folder_validator("plantillas"),
    "referencia": _markdown_folder_validator("referencia"),
    "ejemplos": _markdown_folder_validator("ejemplos"),
    "pruebas": validate_tests,
    "cambios": validate_changelog,
}

# 1.x compatibility aliases
esp = spec
Resultado = ValidationResult
SECCIONES_FASE = PHASE_SECTIONS
SECCIONES_SKILL = SKILL_SECTIONS
SECCIONES_SKILL_RECOMENDADAS = RECOMMENDED_SKILL_SECTIONS
RIESGO_CURL_PIPE = RISK_CURL_PIPE
RIESGO_SECRETO_LITERAL = RISK_LITERAL_SECRET
RIESGO_PEM = RISK_PEM
proceso = validate_process
skills = validate_skills
componentes = validate_components
es_herramienta = is_tool_script
herramientas = validate_tools
andamiaje = validate_scaffolding
pruebas = validate_tests
cambios = validate_changelog
VALIDADORES = VALIDATORS
