"""Passive agent guardrails maintained in a target repo on install, update, or remove.

- `deny` rules in `.claude/settings.json` for the immutable governance core, per-system
  `permisos.rutas.protegidas`, and human-override env vars (`UXYNGRAPHAR_HUMANO`, `UXYNGRAPHAR_HUMAN`).
- AI ignore files (`.cursorignore` and existing `.geminiignore` / `.aiexclude`) for `fuera_de_ia`.
"""

from __future__ import annotations

import json
from pathlib import Path

import specification as spec

base = spec.base
CLAUDE_SETTINGS = ".claude/settings.json"
EXCLUDE_START = "# >>> uxyngraphar (sistemas): fuera del alcance de la IA"
EXCLUDE_END = "# <<< uxyngraphar (sistemas)"
EXCLUSION_FILES = (".cursorignore", ".geminiignore", ".aiexclude")
ALWAYS_CREATED = (".cursorignore",)
FIXED_PATHS = (
    "sistemas-de-gobernanza/**",
    "flujo.uxyn.json",
    "flujos/**",
    "indice.uxyn.md",
    "proceso/MAPA-DE-VINCULOS.md",
    "proceso/PLANES.md",
    "proceso/AREAS.md",
    "proceso/ESTADO.md",
    "proceso/PENDIENTES.md",
    "proceso/ajustes.uxyn.json",
    "proceso/planes/**",
    "proceso/instrucciones/**",
    "proceso/preguntas/**",
    "proceso/herramientas/**",
    "proceso/areas/**",
)
_LEGACY_FIXED = ("trabajo/*/ajustes.uxyn.json",)
_HUMAN_VARS = (base.VARIABLE_HUMANO, "UXYNGRAPHAR_HUMAN")
BASH_HUMAN_RULES = tuple(
    rule
    for var in _HUMAN_VARS
    for rule in (f"Bash({var}=1:*)", f"Bash(export {var}:*)")
)
_SHELL_PATHS = (
    "sistemas-de-gobernanza",
    "flujo.uxyn.json",
    "flujos",
    "indice.uxyn.md",
    "proceso/MAPA-DE-VINCULOS.md",
    "proceso/PLANES.md",
    "proceso/AREAS.md",
    "proceso/ESTADO.md",
    "proceso/PENDIENTES.md",
    "proceso/ajustes.uxyn.json",
    "proceso/planes",
    "proceso/instrucciones",
    "proceso/preguntas",
    "proceso/herramientas",
    "proceso/areas",
)
BASH_WRITE_RULES = tuple(
    f"Bash({cmd} {base.CARPETA_RAIZ}/{path}:*)"
    for path in _SHELL_PATHS
    for cmd in ("rm", "rm -r", "rm -rf", "mv", "tee", "truncate -s 0")
)


def _known_rules(manifests: list[dict]) -> set[str]:
    """Return every rule the engine could have emitted so user-authored rules remain untouched."""
    try:
        import catalog
        all_manifests = [m for _, m in catalog._systems(None).values()]
    except (OSError, ValueError, ImportError):
        all_manifests = []
    paths = [f"{base.CARPETA_RAIZ}/{rel}" for rel in (*FIXED_PATHS, *_LEGACY_FIXED)]
    for manifest in [*manifests, *all_manifests]:
        own = [*base.rutas_permiso(manifest, "protegidas"), *base.rutas_permiso(manifest, "fuera_de_ia")]
        paths += [f"{base.CARPETA_TRABAJO}/{manifest['id']}/{rel}" for rel in own]
    return {f"{action}({path})" for path in paths for action in ("Edit", "Write", "Read")} | set(BASH_HUMAN_RULES) | set(BASH_WRITE_RULES)


def _is_engine_rule(rule: str, known: set[str] | None = None) -> bool:
    """Return True if `rule` is engine-managed (rewritten) rather than user-authored (preserved)."""
    return rule in (known if known is not None else _known_rules([])) or any(var in rule for var in _HUMAN_VARS)


def deny_rules(manifests: list[dict]) -> list[str]:
    """Always protect fixed core paths (incl. proceso/); add per-system paths when installed."""
    paths = [f"{base.CARPETA_RAIZ}/{rel}" for rel in FIXED_PATHS]
    for manifest in manifests or []:
        paths += [f"{base.CARPETA_TRABAJO}/{manifest['id']}/{rel}" for rel in base.rutas_permiso(manifest, "protegidas")]
    read_rules = [f"Read({path})" for path in excluded_ai_paths(manifests or [])]
    return [f"{action}({path})" for path in paths for action in ("Edit", "Write")] + read_rules + list(BASH_HUMAN_RULES) + list(BASH_WRITE_RULES)


def excluded_ai_paths(manifests: list[dict]) -> list[str]:
    return [f"{base.CARPETA_TRABAJO}/{m['id']}/{rel}" for m in manifests for rel in base.rutas_permiso(m, "fuera_de_ia")]


class InvalidClaudeSettingsError(ValueError):
    """`.claude/settings.json` is not valid JSON or has an unexpected shape."""


def read_claude_settings(path: Path) -> dict:
    """Read `.claude/settings.json` as a dict without modifying invalid user-owned JSON."""
    text = Path(path).read_text(encoding="utf-8")
    if not text.strip():
        return {}
    try:
        cfg = json.loads(text)
    except ValueError as exc:
        line_no = getattr(exc, "lineno", "?")
        raise InvalidClaudeSettingsError(
            f"{CLAUDE_SETTINGS} no es JSON válido (línea {line_no}): corrígelo o bórralo; uxyngraphar no lo toca"
        ) from None
    if (
        not isinstance(cfg, dict)
        or not isinstance(cfg.get("permissions", {}), dict)
        or not isinstance(cfg.get("permissions", {}).get("deny", []), list)
    ):
        raise InvalidClaudeSettingsError(
            f"{CLAUDE_SETTINGS}: debe ser un objeto JSON con «permissions.deny» como lista; corrígelo o bórralo"
        )
    return cfg


def _sync_deny_rules(app_root: Path, rules: list[str], manifests: list[dict] | None = None) -> str | None:
    target = app_root / CLAUDE_SETTINGS
    if not target.is_file() and not rules:
        return None
    cfg = read_claude_settings(target) if target.is_file() else {}
    perms = cfg.setdefault("permissions", {})
    current = perms.get("deny", [])
    known = _known_rules(manifests or [])
    updated = [rule for rule in current if not _is_engine_rule(rule, known)] + rules
    if updated == current:
        return None
    perms["deny"] = updated
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return f"{CLAUDE_SETTINGS}: {len(rules)} reglas deny de uxyngraphar"


def _strip_exclusion_block(text: str) -> str:
    if EXCLUDE_START not in text or EXCLUDE_END not in text:
        return text
    before, _, rest = text.partition(EXCLUDE_START)
    after = rest.partition(EXCLUDE_END)[2]
    return before.rstrip("\n") + ("\n" if before.strip() else "") + after.lstrip("\n")


def _sync_exclusions(app_root: Path, paths: list[str]) -> list[str]:
    changes = []
    for filename in EXCLUSION_FILES:
        target = app_root / filename
        if not target.is_file() and not (paths and filename in ALWAYS_CREATED):
            continue
        current = target.read_text(encoding="utf-8") if target.is_file() else ""
        updated = _strip_exclusion_block(current)
        if paths:
            updated = updated + ("\n" if updated and not updated.endswith("\n") else "") + "\n".join([EXCLUDE_START, *paths, EXCLUDE_END]) + "\n"
        if updated == current:
            continue
        if updated.strip():
            target.write_text(updated, encoding="utf-8")
        else:
            target.unlink()
        changes.append(f"{filename}: {len(paths)} rutas fuera del alcance de la IA")
    return changes


def apply_protections(app_root: Path, manifests: list[dict], previous: list[dict] | None = None) -> list[str]:
    """Synchronize guardrails with installed systems and return descriptions of changes made."""
    app_root = Path(app_root)
    changes = [item for item in [_sync_deny_rules(app_root, deny_rules(manifests), [*manifests, *(previous or [])])] if item]
    return changes + _sync_exclusions(app_root, excluded_ai_paths(manifests))


# 1.x compatibility aliases
esp = spec
CLAUDE, EXC_INI, EXC_FIN = CLAUDE_SETTINGS, EXCLUDE_START, EXCLUDE_END
EXCLUSIONES, SIEMPRE, FIJAS = EXCLUSION_FILES, ALWAYS_CREATED, FIXED_PATHS
BASH, BASH_ESCRITURA = BASH_HUMAN_RULES, BASH_WRITE_RULES
AjustesClaudeInvalidos = InvalidClaudeSettingsError
reglas_deny, rutas_fuera_de_ia, leer_ajustes_claude, aplicar = deny_rules, excluded_ai_paths, read_claude_settings, apply_protections
