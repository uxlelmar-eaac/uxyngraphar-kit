"""Governance system naming conventions for the uxyngraphar kit (`NOMENCLATURA.md` / `nomenclatura.json`).

Applies only to kit-owned catalog systems (ids, titles, families, card prefixes/statuses, activation
phrases, scripts, and file names); does not constrain target projects where systems are installed.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

STANDARD = json.loads(
    (Path(__file__).resolve().parents[3] / "common" / "config" / "nomenclatura.json").read_text(encoding="utf-8")
)
ID_PATTERN = re.compile(r"^[a-z]+(?:-[a-z]+){1,4}$")
MAX_ID_LENGTH = 40
MAX_DESCRIPTION_LENGTH = 300
PREFIX_PATTERN = re.compile(r"^[A-Z]{3}$")
SCRIPT_PATTERN = re.compile(r"^(?:verificar-[a-z]+(?:-[a-z]+)*|[a-z]+(?:_[a-z]+)*)\.py$")
DOCUMENT_PATTERN = re.compile(r"^(?:[a-z0-9]+(?:-[a-z0-9]+)*|[A-Z0-9]+(?:-[A-Z0-9]+)*)\.md$")
PHRASE_PATTERN = re.compile(r"^[a-z0-9]+(?:[ -][a-z0-9]+)*$")
README_PHRASES_PATTERN = re.compile(r"«(?:usa el sistema de gobernanza|usa el sistema|sigue el protocolo) ([^»]+)»")


def strip_accents(text: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFD", text) if unicodedata.category(ch) != "Mn")


def _words(phrase: str) -> list[str]:
    return phrase.replace("-", " ").split()


def _is_contained(shorter: str, longer: str) -> bool:
    short_words, long_words = _words(shorter), _words(longer)
    return any(long_words[i:i + len(short_words)] == short_words for i in range(len(long_words) - len(short_words) + 1))


def id_issues(system_id: str) -> list[str]:
    errors: list[str] = []
    if not ID_PATTERN.match(system_id) or len(system_id) > MAX_ID_LENGTH:
        return [
            f"id «{system_id}»: de 2 a 5 palabras en minúsculas ASCII sin dígitos, unidas por guiones, máximo {MAX_ID_LENGTH} caracteres (p. ej. «revision-de-commits»)"
        ]
    words = system_id.split("-")
    if words[0] in STANDARD["verbos"] or words[0].startswith("uxyn"):
        errors.append(f"id «{system_id}»: empieza por el objeto gobernado, no por un verbo ni por el nombre del kit (p. ej. «limpieza-de-commits», no «limpiar-commits»)")
    if words[0] in STANDARD["palabras_funcion"] or words[-1] in STANDARD["palabras_funcion"]:
        errors.append(f"id «{system_id}»: no empieza ni termina con un enlace (el enlace va entre palabras, como en «rutas-de-api»)")
    for word in words:
        if word in STANDARD["abreviaturas"]:
            errors.append(f"id «{system_id}»: sin abreviaturas («{word}»; escríbela completa o elige otra palabra)")
        elif word in STANDARD["palabras_funcion"] and word not in STANDARD["enlaces"]:
            errors.append(f"id «{system_id}»: enlace «{word}» no permitido (usa {', '.join(STANDARD['enlaces'])})")
    return errors


def title_issues(system_id: str, title: str) -> list[str]:
    if "(" in title or ":" in title:
        return [f"título «{title}»: sin paréntesis ni subtítulos (el matiz va en la descripción)"]
    if strip_accents(title).lower().split() != system_id.split("-"):
        return [f"título «{title}»: deben ser las palabras del id, en orden, con tildes (p. ej. «{system_id.replace('-', ' ').capitalize()}»)"]
    if title[:1] != title[:1].upper():
        return [f"título «{title}»: con mayúscula inicial"]
    return []


def _card_statuses(system_id: str, card_spec: dict) -> list[str]:
    """Return statuses used by a card type: both folder-backed `estados` and `status_validos`."""
    del system_id
    return list(dict.fromkeys([*card_spec.get("estados", {}), *(card_spec.get("status_validos") or [])]))


def system_issues(folder: Path, manifest: dict) -> tuple[list[str], list[str]]:
    """Return `(errors, legacy)` for a single system; `legacy` lists statuses pending migration."""
    system_id = manifest.get("id", "")
    errors = id_issues(system_id) + title_issues(system_id, str(manifest.get("titulo", "")))
    if manifest.get("familia") not in STANDARD["familias"]:
        errors.append(f"familia «{manifest.get('familia')}»: una de {', '.join(STANDARD['familias'])}")
    if len(str(manifest.get("descripcion", ""))) > MAX_DESCRIPTION_LENGTH:
        errors.append(f"descripción: máximo {MAX_DESCRIPTION_LENGTH} caracteres")
    legacy: list[str] = []
    valid_statuses = (
        set(STANDARD["status"]["canonicos"])
        | set(STANDARD["status"]["complementarios"])
        | set(STANDARD["status"]["dominio"].get(system_id, []))
    )
    declared_legacy = set(STANDARD["status"]["heredados"].get(system_id, []))
    for card_type, card_spec in manifest.get("fichas", {}).items():
        if not PREFIX_PATTERN.match(card_spec.get("prefijo", "")):
            errors.append(f"fichas.{card_type}.prefijo «{card_spec.get('prefijo')}»: exactamente 3 letras mayúsculas (p. ej. «PRN»; único en todo el catálogo)")
        elif card_spec["prefijo"] in STANDARD["prefijos_reservados"]:
            errors.append(f"fichas.{card_type}.prefijo «{card_spec['prefijo']}»: reservado")
        if card_spec.get("carpeta") in STANDARD.get("carpetas_reservadas", []):
            errors.append(f"fichas.{card_type}.carpeta «{card_spec['carpeta']}»: reservada")
        if card_spec.get("plantilla") != f"plantillas/{card_type}.md":
            errors.append(f"fichas.{card_type}.plantilla: debe ser plantillas/{card_type}.md")
        for variant, variant_path in card_spec.get("variantes", {}).items():
            if variant_path != f"plantillas/{card_type}-{variant}.md":
                errors.append(f"fichas.{card_type}.variantes.{variant}: debe ser plantillas/{card_type}-{variant}.md")
        for status in _card_statuses(system_id, card_spec):
            if status in valid_statuses:
                continue
            if status in declared_legacy:
                legacy.append(f"fichas.{card_type}: status «{status}» heredado (pendiente de pasar al vocabulario)")
            else:
                errors.append(f"fichas.{card_type}: status «{status}» fuera del vocabulario de NOMENCLATURA.md")
    used_statuses = {status for spec in manifest.get("fichas", {}).values() for status in _card_statuses(system_id, spec)}
    for status in sorted(declared_legacy - used_statuses):
        errors.append(f"nomenclatura.json declara el status heredado «{status}», que {system_id} ya no usa: quítalo")
    activation = [str(phrase) for phrase in manifest.get("activacion", [])]
    if activation[:1] != [system_id]:
        errors.append("activacion: la primera frase es el id")
    if system_id.replace("-", " ") not in activation:
        errors.append(f"activacion: falta «{system_id.replace('-', ' ')}» (el id con espacios)")
    for phrase in activation:
        if not PHRASE_PATTERN.match(phrase):
            errors.append(f"activacion «{phrase}»: minúsculas ASCII sin tildes ni signos")
        elif len(_words(phrase)) == 1 and phrase not in STANDARD["frases_de_una_palabra"]:
            errors.append(f"activacion «{phrase}»: al menos dos palabras (o un término de «frases_de_una_palabra»)")
    entry_file = Path(folder) / "readme.uxyn.md"
    if entry_file.is_file():
        content = entry_file.read_text(encoding="utf-8")
        expected_heading = f"# {manifest.get('titulo')}"
        first_line = content.split("\n", 1)[0]
        if first_line != expected_heading:
            errors.append(
                f"readme.uxyn.md: la primera línea debe ser «{expected_heading}» (encontrada: «{first_line}»)"
            )
        for phrase in README_PHRASES_PATTERN.findall(content.split("\n## ", 1)[0]):
            if phrase not in activation:
                errors.append(f"readme.uxyn.md cita «{phrase}», que no está en activacion")
    scripts_dir = Path(folder) / "scripts"
    for script_file in sorted(scripts_dir.glob("*.py")) if scripts_dir.is_dir() else []:
        if not SCRIPT_PATTERN.match(script_file.name):
            errors.append(f"scripts/{script_file.name}: <tema>.py, <tema>_<aspecto>.py o verificar-<tema>.py")
        elif re.split(r"[_.-]", script_file.name)[0] in STANDARD["verbos"] and not script_file.name.startswith("verificar-"):
            errors.append(f"scripts/{script_file.name}: el nombre es el tema (sustantivo), no un verbo")
    for subdir in ("docs", "plantillas"):
        sub_path = Path(folder) / subdir
        for doc_file in sorted(sub_path.rglob("*")) if sub_path.is_dir() else []:
            if doc_file.is_file() and not DOCUMENT_PATTERN.match(doc_file.name):
                errors.append(f"{subdir}/{doc_file.relative_to(sub_path).as_posix()}: kebab-case.md o MAYUSCULAS.md")
            elif doc_file.is_file() and doc_file.name in STANDARD.get("archivos_nucleo", []):
                errors.append(f"{subdir}/{doc_file.relative_to(sub_path).as_posix()}: nombre reservado de un archivo del núcleo")
    return errors, legacy


def check_catalog(systems: dict[str, tuple[Path, dict]]) -> dict[str, tuple[list[str], list[str]]]:
    """Return `{id: (errors, legacy)}` combining per-system rules and cross-catalog collision rules."""
    result = {system_id: system_issues(folder, manifest) for system_id, (folder, manifest) in systems.items()}
    prefixes: dict[str, str] = {}
    phrases: dict[str, str] = {}
    for system_id, (_, manifest) in sorted(systems.items()):
        for card_type, card_spec in manifest.get("fichas", {}).items():
            prefix = card_spec.get("prefijo")
            if prefix in prefixes and prefixes[prefix] != f"{system_id}.{card_type}":
                result[system_id][0].append(f"fichas.{card_type}.prefijo «{prefix}»: ya lo usa {prefixes[prefix]}")
            prefixes.setdefault(prefix, f"{system_id}.{card_type}")
        for other_id in systems:
            if other_id != system_id and other_id.startswith(system_id + "-"):
                result[system_id][0].append(f"id «{system_id}»: es prefijo de «{other_id}»")
        for phrase in manifest.get("activacion", []):
            if phrase in phrases and phrases[phrase] != system_id:
                result[system_id][0].append(f"activacion «{phrase}»: repetida en {phrases[phrase]}")
            phrases.setdefault(phrase, system_id)
    for system_id, (_, manifest) in systems.items():
        for other_id, (_, other_manifest) in systems.items():
            if other_id == system_id:
                continue
            for short_phrase in manifest.get("activacion", []):
                for long_phrase in other_manifest.get("activacion", []):
                    if short_phrase != long_phrase and _is_contained(short_phrase, long_phrase):
                        result[system_id][0].append(f"activacion «{short_phrase}»: está dentro de «{long_phrase}» ({other_id})")
    return result


def singular(word: str) -> str:
    if re.search(r"[nrldz]es$", word):
        return word[:-2]
    return word[:-1] if word.endswith("s") else word


def suggest_prefix(system_id: str, used_prefixes: set[str]) -> str:
    words = [strip_accents(w).upper() for w in system_id.split("-") if w and w not in STANDARD["palabras_funcion"]] or [
        strip_accents(w).upper() for w in system_id.split("-") if w
    ]
    if not words:
        raise ValueError(f"no encuentro un prefijo libre para «{system_id}»: elígelo a mano")

    def combine(letters: str) -> list[str]:
        return [letters[0] + a + b for i, a in enumerate(letters[1:]) for b in letters[i + 2:]] if letters else []

    first_letters = words[0]
    candidates = [first_letters[:3], "".join(w[0] for w in words[:3])] + combine(first_letters)
    # If the first word is short (e.g. `mi-sistema`), fall back to combinations across all id letters.
    all_letters = "".join(words)
    candidates += [all_letters[:3]] + combine(all_letters)
    for candidate in candidates:
        if PREFIX_PATTERN.match(candidate) and candidate not in used_prefixes and candidate not in STANDARD["prefijos_reservados"]:
            return candidate
    raise ValueError(f"no encuentro un prefijo libre para «{system_id}»: elígelo a mano")


# 1.x compatibility aliases
NORMA = STANDARD
ID = ID_PATTERN
MAX_ID = MAX_ID_LENGTH
MAX_DESCRIPCION = MAX_DESCRIPTION_LENGTH
PREFIJO = PREFIX_PATTERN
SCRIPT = SCRIPT_PATTERN
DOCUMENTO = DOCUMENT_PATTERN
FRASE = PHRASE_PATTERN
README_FRASES = README_PHRASES_PATTERN
sin_tildes = strip_accents
_palabras = _words
_contenida = _is_contained
problemas_id = id_issues
problemas_titulo = title_issues
_status = _card_statuses
problemas_sistema = system_issues
revisar_catalogo = check_catalog
proponer_prefijo = suggest_prefix
