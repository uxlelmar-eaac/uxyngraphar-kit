"""Cross-cutting validation of standard pieces, core files, and manifest completeness."""

from __future__ import annotations

import re
from pathlib import Path

import specification as spec

base = spec.base
PLACEHOLDER_PATTERN = re.compile(r"\{\{[^}]*\}\}")
NUMBERED_RULE_PATTERN = re.compile(r"^\d+\. \S", re.M)
SYSTEM_SECTIONS = ("Qué resuelve", "Problemas que cubre", "Fuera de alcance", "Cuándo usarlo", "Entradas y salidas")
MEMORIES_SECTIONS = ("Qué recordar", "Qué no recordar")
LIMITS_SECTIONS = ("Cuándo detenerse y preguntar",)
# Recommended pieces per family (warnings only).
RECOMMENDED_PIECES = {
    "arquitectura": ("proceso", "componentes", "ejemplos"),
    "codigo": ("herramientas", "ejemplos"),
    "seguridad": ("proceso", "herramientas"),
    "proceso": ("proceso", "skills"),
    "documentacion": ("proceso", "plantillas"),
    "producto": ("proceso", "referencia"),
    "plataforma": ("proceso",),
}
COMMON_PIECES = ("cambios",)
MAX_PROBLEMS = 5
UNDECLARED_WARNING = "carpeta propia sin declarar en «extensiones»"


def heading_sections(text: str) -> set[str]:
    return {line[3:].strip() for line in text.splitlines() if line.startswith("## ")}


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _missing_sections(rel_path: str, text: str, required: tuple[str, ...]) -> list[str]:
    present = heading_sections(text)
    return [f"{rel_path}: falta la sección «## {section}»" for section in required if section not in present]


def _check_title(rel_path: str, text: str, expected: str | None = None) -> list[str]:
    first_line = text.lstrip().split("\n", 1)[0]
    if not first_line.startswith("# "):
        return [f"{rel_path}: la primera línea debe ser «# {expected or '<título>'}» (encontrada: «{first_line}»)"]
    if expected and first_line[2:].strip() != expected:
        return [f"{rel_path}: la primera línea debe ser «# {expected}» (encontrada: «{first_line}»)"]
    return []


def _check_placeholders(rel_path: str, text: str) -> list[str]:
    if not PLACEHOLDER_PATTERN.search(text):
        return []
    found = ", ".join(sorted(set(PLACEHOLDER_PATTERN.findall(text)))[:3])
    return [f"{rel_path}: marcadores sin rellenar ({found})"]


def declared_skills(folder: Path) -> dict[str, dict]:
    result = {}
    skills_root = folder / base.PIEZAS["skills"]
    if skills_root.is_dir():
        for entry_dir in sorted(skills_root.iterdir()):
            if entry_dir.is_dir() and (entry_dir / "SKILL.md").is_file():
                result[entry_dir.name] = base.leer_frontmatter(read_text(entry_dir / "SKILL.md"))[0]
    return result


def validate_pieces(folder: Path, manifest: dict) -> tuple[list[str], list[str]]:
    """Return `(errors, warnings)` for declared pieces, top-level structure, and specialization."""
    from . import pieces as pieces_mod

    folder = Path(folder)
    errors: list[str] = []
    warnings: list[str] = []
    declared = [piece for piece in manifest.get("piezas") or [] if piece in base.PIEZAS]
    extensions = base.extensiones_declaradas(manifest)
    if base.extensiones_en_lista(manifest.get("extensiones")):
        warnings.append(
            f"extensiones: es una lista; debe ser un objeto {{\"carpeta\": \"para qué sirve\"}}, p. ej. "
            f"{base.ejemplo_extensiones(manifest.get('extensiones'))}. «uxyngraphar indice-sistema {manifest.get('id')}» "
            "la convierte sola; tus carpetas no se tocan"
        )
    for piece in declared:
        if not (folder / base.PIEZAS[piece]).exists():
            errors.append(f"pieza «{piece}»: declarada pero falta {base.PIEZAS[piece]}")
            continue
        piece_errors, piece_warnings = pieces_mod.VALIDADORES[piece](folder, manifest)
        errors += piece_errors
        warnings += piece_warnings
    for piece, rel_path in base.PIEZAS.items():
        if piece not in declared and (folder / rel_path).exists():
            errors.append(f"{rel_path}: existe pero «{piece}» no está en «piezas»")
    for rel_path in extensions:
        if not (folder / rel_path.strip("/")).exists():
            errors.append(f"extensiones.{rel_path}: declarada pero no existe")
    for name in undeclared_entries(folder, manifest):
        warnings.append(
            f"{name}: {UNDECLARED_WARNING}; se declara sola al regenerar el índice («uxyngraphar indice-sistema "
            f"{manifest.get('id')}») o añade a «extensiones» \"{name}\": \"para qué sirve\". Tu carpeta no se toca; "
            "al publicar tiene que estar declarada"
        )
    warnings += check_specialization(folder, manifest, declared)
    return errors, warnings


def undeclared_entries(folder: Path, manifest: dict) -> list[str]:
    """Top-level entries that are neither core, standard piece, nor declared extension."""
    allowed = base.RESERVADOS | {key.strip("/") for key in base.extensiones_declaradas(manifest)}
    return [
        item.name
        for item in sorted(Path(folder).iterdir())
        if item.name not in allowed and not base.IGNORAR.search(item.name) and not item.name.startswith(".")
    ]


def check_specialization(folder: Path, manifest: dict, declared: list[str]) -> list[str]:
    warnings: list[str] = []
    problems = base.ids_problemas(manifest)
    if len(problems) > MAX_PROBLEMS:
        warnings.append(
            f"alcance: {len(problems)} problemas (más de {MAX_PROBLEMS}); posible sistema generalista, valora dividirlo"
        )
    covered: set[str] = set()
    if "skills" in declared:
        for frontmatter in declared_skills(folder).values():
            covered |= set(frontmatter.get("resuelve") or [])
    if "proceso" in declared:
        for phase in manifest.get("proceso") or []:
            phase_path = folder / "proceso" / f"{phase}.md"
            if phase_path.is_file():
                covered |= set(base.leer_frontmatter(read_text(phase_path))[0].get("resuelve") or [])
    if "skills" in declared or "proceso" in declared:
        for problem in sorted(problems - covered):
            warnings.append(f"alcance: el problema «{problem}» no lo cubre ninguna fase ni skill")
    missing = [piece for piece in (*RECOMMENDED_PIECES.get(manifest.get("familia"), ()), *COMMON_PIECES) if piece not in declared]
    if missing:
        warnings.append(f"completitud: piezas recomendadas para «{manifest.get('familia')}» que faltan: {', '.join(missing)}")
    return warnings


def completeness_summary(folder: Path, manifest: dict) -> dict:
    """Summary for `validate --completeness`: present pieces, missing recommended pieces, and extensions."""
    declared = [piece for piece in manifest.get("piezas") or [] if piece in base.PIEZAS]
    recommended = [*RECOMMENDED_PIECES.get(manifest.get("familia"), ()), *COMMON_PIECES]
    return {
        "piezas": declared,
        "faltan_recomendadas": [piece for piece in recommended if piece not in declared],
        "otras_disponibles": [piece for piece in base.PIEZAS if piece not in declared and piece not in recommended],
        "extensiones": sorted(key.strip("/") for key in base.extensiones_declaradas(manifest)),
        "problemas": sorted(base.ids_problemas(manifest)),
    }


def validate_limits_and_permissions(folder: Path, manifest: dict) -> list[str]:
    """Validate `limites.uxyn.md` and `permisos.uxyn.md` (block up to date and declared scripts exist)."""
    import uxyn_permisos as permissions
    errors: list[str] = []
    limits_path = folder / base.LIMITES
    if limits_path.is_file():
        text = read_text(limits_path)
        errors += _check_title(base.LIMITES, text, "Límites")
        if not NUMBERED_RULE_PATTERN.search(text):
            errors.append(f"{base.LIMITES}: al menos una regla numerada («1. …»)")
        errors += _missing_sections(base.LIMITES, text, LIMITS_SECTIONS)
        errors += _check_placeholders(base.LIMITES, text)
    perms_path = folder / base.PERMISOS
    if perms_path.is_file():
        text = read_text(perms_path)
        errors += _check_title(base.PERMISOS, text, "Permisos")
        errors += _check_placeholders(base.PERMISOS, text)
        if not permissions.al_dia(folder):
            errors.append(
                f"{base.PERMISOS}: el bloque de permisos no corresponde al manifiesto; "
                f"ejecuta «uxyngraphar indice-sistema {manifest['id']}»"
            )
    errors += [f"permisos.acciones: no existe {script}" for script in permissions.scripts_que_faltan(folder, manifest, spec.COMUN)]
    return errors


def validate_core(folder: Path, manifest: dict) -> list[str]:
    """Validate `sistema.uxyn.md`, `memorias.uxyn.md`, `limites.uxyn.md`, `permisos.uxyn.md`, and `readme.uxyn.md`."""
    errors: list[str] = []
    desc_path = folder / base.DESCRIPCION
    if desc_path.is_file():
        text = read_text(desc_path)
        errors += _check_title(base.DESCRIPCION, text, manifest.get("titulo"))
        errors += _missing_sections(base.DESCRIPCION, text, SYSTEM_SECTIONS)
        errors += _check_placeholders(base.DESCRIPCION, text)
        for problem in sorted(base.ids_problemas(manifest)):
            if f"`{problem}`" not in text:
                errors.append(f"{base.DESCRIPCION}: «Problemas que cubre» no menciona `{problem}`")
    mem_path = folder / base.MEMORIAS
    if mem_path.is_file():
        text = read_text(mem_path)
        errors += _check_title(base.MEMORIAS, text, "Memorias")
        errors += _missing_sections(base.MEMORIAS, text, MEMORIES_SECTIONS)
        errors += _check_placeholders(base.MEMORIAS, text)
    errors += validate_limits_and_permissions(folder, manifest)
    for rel_path in (base.ENTRADA, base.MANIFIESTO):
        if (folder / rel_path).is_file():
            errors += _check_placeholders(rel_path, read_text(folder / rel_path))
    return errors


# 1.x compatibility aliases
esp = spec
MARCADOR = PLACEHOLDER_PATTERN
REGLA_NUMERADA = NUMBERED_RULE_PATTERN
SECCIONES_SISTEMA = SYSTEM_SECTIONS
SECCIONES_MEMORIAS = MEMORIES_SECTIONS
SECCIONES_LIMITES = LIMITS_SECTIONS
RECOMENDADAS = RECOMMENDED_PIECES
COMUNES = COMMON_PIECES
MAX_PROBLEMAS = MAX_PROBLEMS
AVISO_SIN_DECLARAR = UNDECLARED_WARNING
secciones = heading_sections
leer = read_text
_faltan_secciones = _missing_sections
_titulo = _check_title
_marcadores = _check_placeholders
skills_declaradas = declared_skills
validar = validate_pieces
sin_declarar = undeclared_entries
especializacion = check_specialization
completitud = completeness_summary
limites_y_permisos = validate_limits_and_permissions
nucleo = validate_core