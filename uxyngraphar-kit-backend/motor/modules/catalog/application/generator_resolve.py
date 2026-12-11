"""Catalog system generator rendering, disk emission, and pending-work reporting."""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

import catalog
import entry
import naming
import pieces
import specification as spec_mod

base = spec_mod.base


def _check_resolves(location: str, values, problem_ids: set[str]) -> list[str]:
    if values is None:
        return []
    if not _is_str_list(values):
        return [f"{location}.resuelve: lista de ids de «problemas»"]
    return [f"{location}.resuelve: cita «{val}», que no está en «problemas»" for val in values if val not in problem_ids]


def _used_prefixes(systems: dict[str, tuple[Path, dict]]) -> dict[str, str]:
    return {
        card.get("prefijo"): f"{system_id}.{card_type}"
        for system_id, (_, manifest) in systems.items()
        for card_type, card in manifest.get("fichas", {}).items()
    }


def _bullets(items) -> str:
    return "\n".join(f"- {item}" for item in items)


def _numbered(items) -> str:
    return "\n".join(f"{idx}. {item}" for idx, item in enumerate(items, 1))


def _fm_list(items) -> str:
    return "[" + ", ".join(items or []) + "]"


def _render_system_md(spec: dict) -> str:
    out_of_scope = [
        f"{item['tema']}: " + (f"`{item['derivar_a']}`" if item.get("derivar_a") else "no lo cubre el kit") + "."
        for item in spec["fuera_de_alcance"]
    ]
    parts = [
        f"# {spec['titulo']}", spec["resumen"],
        "## Qué resuelve", spec["que_resuelve"],
        "## Problemas que cubre", _bullets(f"`{p['id']}`: {p['descripcion']}" for p in spec["problemas"]),
        "## Fuera de alcance", _bullets(out_of_scope),
        "## Cuándo usarlo", _bullets(spec["cuando_usarlo"]),
    ]
    if spec.get("cuando_no_usarlo"):
        parts += ["## Cuándo no usarlo", _bullets(spec["cuando_no_usarlo"])]
    parts += ["## Entradas y salidas", _bullets([f"Entradas: {spec['entradas']}", f"Salidas: {spec['salidas']}"])]
    if spec.get("complementarios"):
        parts += ["## Sistemas complementarios", _bullets(f"`{c['id']}`: {c['motivo']}" for c in spec["complementarios"])]
    return "\n\n".join(parts) + "\n"


def _render_memories_md(spec: dict) -> str:
    memories = spec.get("memorias") or DEFAULT_MEMORIES
    system_id = spec["id"]
    return (
        f"# Memorias\n\nLo que el agente y la persona acuerdan recordar de este proyecto al trabajar con {spec['titulo'].lower()}.\n\n"
        f"Viven en `{base.CARPETA_TRABAJO}/{system_id}/memorias/` y se gestionan con "
        f"`python3 {base.CARPETA_SISTEMAS_DE_GOBERNANZA}/{system_id}/scripts/uxyn/memorias.py`. El agente las lee al activar el "
        "sistema, aplica las vigentes y propone nuevas (quedan «propuesta»); solo una persona las aprueba o archiva (`--humano`).\n\n"
        f"## Qué recordar\n\n{_bullets(memories['recordar'])}\n\n## Qué no recordar\n\n{_bullets(memories['no_recordar'])}\n"
    )


def _render_readme(spec: dict) -> str:
    text = f"# {spec['titulo']}\n\n{entry.START_MARKER}\n{entry.END_MARKER}\n"
    if spec.get("decide_la_persona"):
        text += "\n## Lo que decide la persona\n\n" + _bullets(spec["decide_la_persona"]) + "\n"
    return text


def _render_limits_md(spec: dict) -> str:
    limits = spec.get("limites") or DEFAULT_LIMITS
    rules = [rule.replace("<id>", spec["id"]) for rule in limits["reglas"]]
    return (
        "# Límites\n\nSe cumplen en todo el trabajo del sistema. Romper uno lo decide una persona.\n\n"
        + _numbered(rules) + "\n\n## Cuándo detenerse y preguntar\n\n" + _bullets(limits["detenerse"]) + "\n"
    )


def _render_permissions_md(spec: dict) -> str:
    import uxyn_permisos as permissions
    text = (
        f"# Permisos\n\nQué hace el agente solo y qué decide una persona al trabajar con {spec['titulo'].lower()}. "
        "El bloque siguiente se genera a partir de «permisos» en `sistema.uxyn.json`; lo demás es del autor.\n\n"
        f"{permissions.INICIO}\n{permissions.FIN}\n"
    )
    if spec.get("decide_la_persona"):
        text += "\n## Por qué\n\n" + _bullets(spec["decide_la_persona"]) + "\n"
    return text


def _render_phase_md(phase: dict) -> str:
    parts = [
        f"---\nfase: {phase['fase']}\nresuelve: {_fm_list(phase.get('resuelve'))}\nskills: {_fm_list(phase.get('skills'))}\n---",
        f"# Fase: {phase.get('titulo') or phase['fase'].replace('-', ' ')}",
    ]
    if _is_nonempty_str(phase.get("condicion")):
        parts.append(phase["condicion"])
    parts += ["## Objetivo", phase["objetivo"]]
    if phase.get("entradas"):
        parts += ["## Entradas", _bullets(phase["entradas"])]
    parts += ["## Pasos", _numbered(phase["pasos"]), "## Criterio de salida", _bullets(phase["criterio_salida"])]
    return "\n\n".join(parts) + "\n"


def _render_skill_md(skill: dict) -> str:
    parts = [
        f"---\nname: {skill['nombre']}\ndescription: {skill['descripcion']}\nresuelve: {_fm_list(skill.get('resuelve'))}\n---",
        f"# {skill.get('titulo') or skill['nombre'].replace('-', ' ').capitalize()}",
        "## Cuándo usarla", _bullets(skill["cuando"]),
    ]
    if skill.get("cuando_no"):
        parts += ["## Cuándo no usarla", _bullets(skill["cuando_no"])]
    if skill.get("entradas"):
        parts += ["## Entradas", _bullets(skill["entradas"])]
    parts += ["## Pasos", _numbered(skill["pasos"])]
    if skill.get("validacion"):
        parts += ["## Validación", _bullets(skill["validacion"])]
    if skill.get("resultado"):
        parts += ["## Resultado", _bullets(skill["resultado"])]
    return "\n\n".join(parts) + "\n"


def _render_card_md(card_spec: dict) -> str:
    seed = (catalog.PIECE_SEEDS / "plantillas" / "plantillas" / "ficha.md").read_text(encoding="utf-8")
    sections = card_spec.get("secciones") or []
    if not sections:
        return seed
    return seed.replace("…\n", "".join(f"## {section}\n\n…\n\n" for section in sections).rstrip("\n") + "\n")


def _render_example_md(example: dict) -> str:
    return (
        f"# Caso: {example['titulo']}\n\n## Pedido\n\n{example['pedido']}\n\n## Recorrido\n\n{example['recorrido']}\n\n"
        f"## Resultado\n\n{example['resultado']}\n"
    )


def _card_definition(card_type: str, card_spec: dict, prefix: str, single: bool) -> dict:
    definition = {
        "carpeta": card_spec.get("carpeta", "." if single else card_type),
        "prefijo": prefix,
        "plantilla": f"plantillas/{card_type}.md",
        "inicial": card_spec.get("inicial"),
    }
    for key in ("estados", "status_validos", "solo_humano", "espera_humano", "comandos", "variantes"):
        if key in card_spec:
            definition[key] = card_spec[key]
    return definition


def _write_from_spec(folder: Path, spec: dict, used_prefixes: dict[str, str]) -> None:
    system_id = spec["id"]

    def write_rel(rel: str, text: str) -> None:
        (folder / rel).parent.mkdir(parents=True, exist_ok=True)
        (folder / rel).write_text(text, encoding="utf-8")

    manifest = base.leer_manifiesto(folder)
    phrases = [system_id, system_id.replace("-", " "), *(spec.get("activacion") or [])]
    manifest["activacion"] = list(dict.fromkeys(phrases))
    manifest["descripcion"] = spec["descripcion"]
    manifest["alcance"] = {
        "problemas": [{"id": p["id"], "descripcion": p["descripcion"]} for p in spec["problemas"]],
        "fuera_de_alcance": [{"tema": f["tema"], "derivar_a": f.get("derivar_a")} for f in spec["fuera_de_alcance"]],
    }
    manifest["piezas"] = sorted({*pieces_for_spec(spec), *(["pruebas"] if (folder / "pruebas").is_dir() else [])}, key=list(base.PIEZAS).index)
    if spec.get("enrutamiento"):
        manifest["enrutamiento"] = spec["enrutamiento"]
    if spec.get("ajustes"):
        manifest["ajustes"] = spec["ajustes"]
    manifest["permisos"] = json.loads(json.dumps(spec.get("permisos") or EMPTY_PERMISSIONS))
    write_rel(base.LIMITES, _render_limits_md(spec))
    write_rel(base.PERMISOS, _render_permissions_md(spec))
    if spec.get("proceso"):
        manifest["proceso"] = [phase["fase"] for phase in spec["proceso"]]
        for phase in spec["proceso"]:
            write_rel(f"proceso/{phase['fase']}.md", _render_phase_md(phase))
    for skill in spec.get("skills") or []:
        write_rel(f"skills/{skill['nombre']}/SKILL.md", _render_skill_md(skill))
    if spec.get("fichas"):
        available = dict(used_prefixes)
        manifest["fichas"] = {}
        for card_type, card_spec in spec["fichas"].items():
            prefix = card_spec.get("prefijo") or naming.suggest_prefix(
                system_id if len(spec["fichas"]) == 1 else f"{card_type}-{system_id}", set(available)
            )
            available[prefix] = f"{system_id}.{card_type}"
            manifest["fichas"][card_type] = _card_definition(card_type, card_spec, prefix, len(spec["fichas"]) == 1)
            write_rel(f"plantillas/{card_type}.md", _render_card_md(card_spec))
    for example in spec.get("ejemplos") or []:
        write_rel(f"ejemplos/{example['nombre']}.md", _render_example_md(example))
    write_rel("CHANGELOG.md", f"# Cambios\n\n## {manifest['version']}\n\n- Primera versión, generada desde una especificación.\n")
    write_rel(base.DESCRIPCION, _render_system_md(spec))
    write_rel(base.MEMORIAS, _render_memories_md(spec))
    write_rel(base.ENTRADA, _render_readme(spec))
    (folder / base.MANIFIESTO).write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    entry.update_entry(folder)


def _final_errors(folder: Path, root: Path | None) -> list[str]:
    systems = catalog._systems(root)
    systems[folder.name] = (folder, base.leer_manifiesto(folder))
    naming_errors = naming.check_catalog(systems)[folder.name][0]
    return spec_mod.validate_system(folder) + [f"{catalog.NAMING_PREFIX}{err}" for err in naming_errors]


def generate_from_spec(spec: dict, apply: bool = False, root: Path | None = None) -> dict:
    """Generate a full system from `spec`; writes into the catalog only when `apply=True` and valid."""
    validation = validate_spec(spec, root)
    system_id = spec.get("id") if isinstance(spec, dict) else None
    result = {"id": system_id, "ruta": None, "aplicado": False, "archivos": [], **validation}
    if validation["errores"]:
        return result
    destination = catalog.catalog_dir(root) / system_id
    catalog.catalog_dir(root).mkdir(parents=True, exist_ok=True)
    temp_dir = Path(tempfile.mkdtemp(prefix=HIDDEN_PREFIX, dir=catalog.catalog_dir(root)))
    try:
        extra = [p for p in pieces_for_spec(spec) if p not in GENERATED_PIECES and p != "pruebas"] + ["pruebas", "cambios"]
        folder = catalog.create_system(system_id, spec["titulo"], spec["descripcion"], root=temp_dir, family=spec["familia"], pieces=extra)
        _write_from_spec(folder, spec, _used_prefixes(catalog._systems(root)))
        result["errores"] = _final_errors(folder, root)
        result["avisos"] = validation["avisos"] + spec_mod.system_warnings(folder)
        result["archivos"] = base.archivos_del_sistema(folder)
        if apply and not result["errores"]:
            if destination.exists():
                raise FileExistsError(f"ya existe {destination}")
            folder.rename(destination)
            result.update(ruta=str(destination), aplicado=True)
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
    return result


def list_placeholders(folder: Path) -> list[dict]:
    """Return remaining `{{...}}` placeholders with file path and line number (excluding card templates)."""
    found = []
    for rel_path in sorted(base.archivos_del_sistema(folder), key=lambda r: (r not in CORE_FILES, r != base.DESCRIPCION, r)):
        if not rel_path.endswith((".md", ".json")) or rel_path.startswith(NO_PLACEHOLDER_PREFIXES):
            continue
        for line_no, line in enumerate((folder / rel_path).read_text(encoding="utf-8").splitlines(), 1):
            for marker in pieces.MARCADOR.findall(line):
                found.append({"archivo": rel_path, "linea": line_no, "marcador": marker, "texto": line.strip()})
    return found


def pending_work(system_id: str, root: Path | None = None) -> dict:
    """Return prioritized remaining work and the concrete next action for a catalog system.

    `listo` = development complete (no errors, no `{{…}}` markers); `publicable` adds the
    `implementado` content gate (ESPECIFICACION §2.6). The gate joins the next-step chain
    between markers and recommended pieces, so `siguiente` always points at what stands
    between the system and publishing.
    """
    folder = catalog.system_dir(system_id, root)
    manifest = base.leer_manifiesto(folder)
    errors = _final_errors(folder, root)
    markers = list_placeholders(folder)
    comp = pieces.completitud(folder, manifest)
    warnings = [w for w in spec_mod.system_warnings(folder) if "marcadores sin rellenar" not in w]
    real_errors = [e for e in errors if "marcadores sin rellenar" not in e]
    import implementado
    gate = implementado.evaluate(folder)
    gate_errors = [] if gate["implementado"] else [f"implementado: {err}" for err in gate["errores"]]
    in_core = [item for item in markers if item["archivo"] in CORE_FILES]
    if in_core:
        first = in_core[0]
        next_step = f"Rellena {first['marcador']} en {first['archivo']}:{first['linea']} (el núcleo no valida con marcadores)"
    elif real_errors:
        next_step = f"Corrige: {real_errors[0]}"
    elif markers:
        first = markers[0]
        next_step = f"Rellena {first['marcador']} en {first['archivo']}:{first['linea']}"
    elif gate_errors:
        next_step = f"Para publicar, completa la compuerta «implementado»: {gate_errors[0].removeprefix('implementado: ')}"
    elif comp["faltan_recomendadas"]:
        piece = comp["faltan_recomendadas"][0]
        next_step = f"Valora la pieza recomendada «{piece}»: uxyngraphar pieza {system_id} agregar {piece}"
    elif warnings:
        next_step = f"Revisa el aviso: {warnings[0]}"
    else:
        next_step = (
            f"Listo para publicar: anota el cambio en CHANGELOG.md, sube la versión si procede (uxyngraphar version {system_id} …) "
            f"y publica con uxyngraphar publicar {system_id}"
        )
    return {
        "id": system_id, "listo": not errors and not markers, "publicable": not errors and not markers and gate["implementado"],
        "errores": errors, "marcadores": markers, "implementado": gate,
        "faltan_recomendadas": comp["faltan_recomendadas"], "avisos": warnings, "siguiente": next_step,
    }


# 1.x compatibility aliases
_resuelve, _prefijos_usados = _check_resolves, _used_prefixes
_vinetas, _numeradas, _lista_fm = _bullets, _numbered, _fm_list
_sistema_md, _memorias_md, _readme = _render_system_md, _render_memories_md, _render_readme
_limites_md, _permisos_md, _fase_md, _skill_md = _render_limits_md, _render_permissions_md, _render_phase_md, _render_skill_md
_ficha_md, _ejemplo_md, _definicion_ficha = _render_card_md, _render_example_md, _card_definition
_escribir, _errores_finales, marcadores, pendientes = _write_from_spec, _final_errors, list_placeholders, pending_work


def desde_spec(spec: dict, aplicar: bool = False, raiz: Path | None = None) -> dict:
    return generate_from_spec(spec, apply=aplicar, root=raiz)


from .generator import (  # noqa: E402, F401
    CORE_FILES,
    DEFAULT_LIMITS,
    DEFAULT_MEMORIES,
    EMPTY_PERMISSIONS,
    GENERATED_PIECES,
    HIDDEN_PREFIX,
    NO_PLACEHOLDER_PREFIXES,
    _is_nonempty_str,
    _is_str_list,
    pieces_for_spec,
    validate_spec,
)

