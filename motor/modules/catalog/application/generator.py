"""Catalog system generator for humans and AI agents (`GENERADOR.md` and `GUIA-PARA-AGENTES.md`).

Supports two modes on top of `catalog.create_system`:
  - complete (`desde_spec`): writes the entire system from a JSON spec in a hidden folder and promotes it only if valid;
  - guided (`catalog.create_system` + `pendientes`): leaves `{{...}}` placeholders and reports what remains.
"""
from __future__ import annotations

import json
import shutil  # noqa: F401
import tempfile  # noqa: F401
from pathlib import Path

import catalog
import entry
import naming
import pieces
import specification as spec_mod

base = spec_mod.base
SPEC_FORMAT = 1
HIDDEN_PREFIX = ".generando-"
REQUIRED_TEXT_FIELDS = ("id", "titulo", "descripcion", "familia", "resumen", "que_resuelve", "entradas", "salidas")
GENERATED_PIECES = ("proceso", "skills", "plantillas", "ejemplos", "cambios")
CORE_FILES = base.NUCLEO
DEFAULT_LIMITS = {
    "reglas": [f"Solo se escribe en `{base.CARPETA_TRABAJO}/<id>/` y en el código que el pedido pida."],
    "detenerse": ["El pedido cae fuera del alcance del sistema o pide una acción de «Solo una persona» (permisos.uxyn.md)."],
}
EMPTY_PERMISSIONS = {"rutas": {"protegidas": [], "fuera_de_ia": []}, "acciones": {"agente": [], "solo_persona": []}}
DEFAULT_MEMORIES = {
    "recordar": [
        "Acuerdos con la persona sobre cómo aplicar este sistema en el proyecto que no están escritos en otra parte.",
        "Particularidades del proyecto que cambian la forma de trabajar del sistema (rutas, nombres, excepciones aceptadas).",
    ],
    "no_recordar": [
        "Lo que ya vive en fichas, en el código o en otro sistema: se enlaza, no se copia.",
        "Datos que caducan enseguida (estado de una tarea, ramas, fechas sueltas) y secretos o credenciales.",
    ],
}
NO_PLACEHOLDER_PREFIXES = ("plantillas/",)  # card templates intentionally contain {{id}}, {{status}}
SPEC_HELP = {
    "formato": f"versión del formato de especificación (hoy {SPEC_FORMAT})",
    "id": "2 a 5 palabras kebab-case; empieza por el objeto gobernado (NOMENCLATURA.md)",
    "titulo": "las palabras del id, en orden, con tildes y mayúscula inicial",
    "descripcion": "una frase (máx. 300 caracteres) para el catálogo",
    "familia": " | ".join(naming.STANDARD["familias"]),
    "activacion": "frases extra para activarlo (el id y el id con espacios se añaden solos)",
    "resumen": "una o dos frases: qué garantiza el sistema (abre sistema.uxyn.md)",
    "que_resuelve": "el problema de fondo en lenguaje llano: qué sale mal sin el sistema",
    "problemas": "[{id: síntoma en kebab-case, descripcion}] — idealmente 1 a 5",
    "fuera_de_alcance": "[{tema, derivar_a: id de un sistema del catálogo o null}] — al menos uno",
    "cuando_usarlo / cuando_no_usarlo": "listas de situaciones concretas",
    "entradas / salidas": "qué necesita del proyecto o de la persona / qué deja",
    "complementarios": "[{id, motivo}] sistemas del catálogo que se combinan con este",
    "decide_la_persona": "lo que solo decide una persona (va al README)",
    "limites": "{reglas: [reglas duras y comprobables], detenerse: [cuándo parar y preguntar]} → limites.uxyn.md (núcleo; si falta, texto genérico)",
    "permisos": "{rutas: {protegidas, fuera_de_ia}, acciones: {agente, solo_persona}} → «permisos» del manifiesto y permisos.uxyn.md (núcleo)",
    "proceso": "[{fase, titulo?, condicion?, objetivo, entradas?, pasos, criterio_salida, resuelve, skills?}] en orden",
    "skills": "[{nombre, titulo?, descripcion, resuelve, cuando, pasos, resultado?}] una acción por skill",
    "fichas": "{tipo: {prefijo?, inicial, estados: {status: carpeta} o status_validos, solo_humano?, espera_humano?, secciones?}}",
    "ajustes": "valores por defecto que cada proyecto puede cambiar en su ajustes.json",
    "ejemplos": "[{nombre, titulo, pedido, recorrido, resultado}] casos resueltos",
    "memorias": "{recordar: [qué conviene memorizar del proyecto], no_recordar: [qué no]} → memorias.uxyn.md (núcleo; si falta, texto genérico)",
    "piezas_extra": f"piezas que se añaden con marcadores para completar a mano: {', '.join(p for p in base.PIEZAS if p not in GENERATED_PIECES)}",
}


def spec_template(system_id: str = "contratos-de-pago", family: str = "proceso") -> dict:
    """Return a structurally valid starter specification ready to customize."""
    title = system_id.replace("-", " ").capitalize()
    return {
        "_ayuda": SPEC_HELP,
        "formato": SPEC_FORMAT,
        "id": system_id,
        "titulo": title,
        "descripcion": f"Qué hace {title.lower()}, en una frase.",
        "familia": family,
        "activacion": [],
        "resumen": "Qué garantiza el sistema y en qué trabajo se usa.",
        "que_resuelve": "Qué sale mal hoy sin este sistema.",
        "problemas": [{"id": "sintoma-principal", "descripcion": "El síntoma concreto que se ve en el proyecto."}],
        "fuera_de_alcance": [{"tema": "Lo que este sistema no resuelve", "derivar_a": None}],
        "cuando_usarlo": ["Situación concreta en la que se activa."],
        "cuando_no_usarlo": ["Situación en la que no aplica."],
        "entradas": "Qué necesita del proyecto o de la persona.",
        "salidas": f"Qué deja (fichas en {base.CARPETA_TRABAJO}/{system_id}/, código, informes).",
        "complementarios": [],
        "decide_la_persona": ["Qué aprueba o rechaza solo una persona."],
        "limites": {"reglas": ["Regla dura y comprobable."], "detenerse": ["Cuándo el agente no sigue solo."]},
        "permisos": json.loads(json.dumps(EMPTY_PERMISSIONS)),
        "proceso": [{"fase": "preparar", "objetivo": "Qué queda claro antes de tocar nada.", "entradas": ["Qué se lee."],
                     "pasos": ["Paso concreto, con el comando o archivo exacto."], "criterio_salida": ["Cómo se sabe que terminó."],
                     "resuelve": ["sintoma-principal"], "skills": ["accion-principal"]}],
        "skills": [{"nombre": "accion-principal", "descripcion": "Qué hace la skill y cuándo usarla, en una frase.",
                    "resuelve": ["sintoma-principal"], "cuando": ["Situación que la dispara."],
                    "cuando_no": ["Petición parecida que debe ir a otra skill o sistema."],
                    "entradas": ["Qué necesita: ruta, texto, ficha o dato del proyecto."],
                    "pasos": ["Paso concreto, con el comando o archivo exacto."],
                    "validacion": ["Cómo se comprueba que el resultado es correcto."],
                    "resultado": ["Qué deja hecho."]}],
        "ajustes": {},
        "ejemplos": [],
        "memorias": {"recordar": ["Qué dato del proyecto necesita este sistema y se pierde entre conversaciones."],
                     "no_recordar": ["Lo que ya vive en fichas, código u otros sistemas."]},
        "piezas_extra": [],
    }


def _is_nonempty_str(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_str_list(value, minimum: int = 0) -> bool:
    return isinstance(value, list) and len(value) >= minimum and all(_is_nonempty_str(item) for item in value)


def _find_placeholders(value, location: str = "") -> list[str]:
    if isinstance(value, str):
        match = pieces.MARCADOR.search(value)
        return [f"{location or 'spec'}: contiene el marcador {match.group()}"] if match else []
    if isinstance(value, dict):
        return [err for k, v in value.items() if k != "_ayuda" for err in _find_placeholders(v, f"{location}.{k}" if location else k)]
    if isinstance(value, list):
        return [err for idx, item in enumerate(value) for err in _find_placeholders(item, f"{location}[{idx}]")]
    return []


def _is_frontmatter_safe(value: str) -> bool:
    return "\n" not in value and " #" not in value


def pieces_for_spec(spec: dict) -> list[str]:
    """Return the protocol-ordered list of pieces that will be generated for `spec`."""
    selected = {"cambios", *(spec.get("piezas_extra") or [])}
    for key in ("proceso", "skills", "ejemplos"):
        if spec.get(key):
            selected.add(key)
    if spec.get("fichas"):
        selected.add("plantillas")
    return [piece for piece in base.PIEZAS if piece in selected]


def validate_spec(spec, root: Path | None = None) -> dict:
    """Return `{"errores": [...], "avisos": [...]}` for `spec` without writing to disk."""
    if not isinstance(spec, dict):
        return {"errores": ["la especificación debe ser un objeto JSON"], "avisos": []}
    errors: list[str] = []
    warnings: list[str] = []
    if spec.get("formato", SPEC_FORMAT) != SPEC_FORMAT:
        errors.append(f"formato: este motor genera el formato {SPEC_FORMAT}")
    for field in REQUIRED_TEXT_FIELDS:
        if not _is_nonempty_str(spec.get(field)):
            errors.append(f"{field}: obligatorio (texto)")
    if errors:
        return {"errores": errors, "avisos": warnings}
    system_id = spec["id"]
    errors += naming.id_issues(system_id) + naming.title_issues(system_id, spec["titulo"])
    if spec["familia"] not in naming.STANDARD["familias"]:
        errors.append(f"familia «{spec['familia']}»: una de {', '.join(naming.STANDARD['familias'])}")
    if len(spec["descripcion"]) > naming.MAX_DESCRIPTION_LENGTH:
        errors.append(f"descripcion: máximo {naming.MAX_DESCRIPTION_LENGTH} caracteres")
    systems = catalog._systems(root)
    if system_id in systems:
        errors.append(f"id «{system_id}»: ya existe en el catálogo")
    errors += [
        f"id «{system_id}»: choca con «{other}» (uno es prefijo del otro)"
        for other in systems
        if other != system_id and (other.startswith(system_id + "-") or system_id.startswith(other + "-"))
    ]
    activation = spec.get("activacion", [])
    if not _is_str_list(activation):
        errors.append("activacion: lista de frases")
    else:
        errors += [f"activacion «{p}»: minúsculas ASCII sin tildes ni signos" for p in activation if not naming.PHRASE_PATTERN.match(p)]

    problems = spec.get("problemas")
    problem_ids: set[str] = set()
    if not isinstance(problems, list) or not problems:
        errors.append("problemas: al menos uno {id, descripcion}")
    else:
        for idx, item in enumerate(problems):
            if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not base.ID_VALIDO.match(item["id"]) or not _is_nonempty_str(item.get("descripcion")):
                errors.append(f"problemas[{idx}]: {{id: kebab-case, descripcion: texto}}")
            elif item["id"] in problem_ids:
                errors.append(f"problemas: id repetido «{item['id']}»")
            else:
                problem_ids.add(item["id"])
        if len(problems) > pieces.MAX_PROBLEMAS:
            warnings.append(f"problemas: {len(problems)} (más de {pieces.MAX_PROBLEMAS}); posible sistema generalista, valora dividirlo")

    out_of_scope = spec.get("fuera_de_alcance")
    if not isinstance(out_of_scope, list) or not out_of_scope:
        errors.append("fuera_de_alcance: al menos una entrada {tema, derivar_a}")
    else:
        for idx, item in enumerate(out_of_scope):
            delegate = item.get("derivar_a") if isinstance(item, dict) else None
            if not isinstance(item, dict) or not _is_nonempty_str(item.get("tema")):
                errors.append(f"fuera_de_alcance[{idx}]: {{tema: texto, derivar_a: id o null}}")
            elif delegate is not None and delegate not in systems:
                errors.append(f"fuera_de_alcance[{idx}].derivar_a «{delegate}»: no es un sistema del catálogo (o null)")
    if not _is_str_list(spec.get("cuando_usarlo"), 1):
        errors.append("cuando_usarlo: al menos una situación")
    for field in ("cuando_no_usarlo", "decide_la_persona"):
        if field in spec and not _is_str_list(spec[field]):
            errors.append(f"{field}: lista de textos")
    for idx, comp in enumerate(spec.get("complementarios") or []):
        if not isinstance(comp, dict) or comp.get("id") not in systems or not _is_nonempty_str(comp.get("motivo")):
            errors.append(f"complementarios[{idx}]: {{id: sistema del catálogo, motivo: texto}}")

    limits = spec.get("limites")
    if limits is not None and (not isinstance(limits, dict) or not _is_str_list(limits.get("reglas"), 1) or not _is_str_list(limits.get("detenerse"), 1)):
        errors.append("limites: {reglas: al menos una, detenerse: al menos una}")
    elif limits is None:
        warnings.append("limites: sin «limites»; limites.uxyn.md saldrá con reglas genéricas")
    if "permisos" in spec:
        errors += base.validar_permisos(spec["permisos"])

    skill_names: set[str] = set()
    for idx, item in enumerate(spec.get("skills") or []):
        loc = f"skills[{idx}]"
        if not isinstance(item, dict) or not isinstance(item.get("nombre"), str) or not base.ID_VALIDO.match(item["nombre"]):
            errors.append(f"{loc}.nombre: kebab-case")
            continue
        if item["nombre"] in skill_names:
            errors.append(f"{loc}: skill repetida «{item['nombre']}»")
        skill_names.add(item["nombre"])
        if not _is_nonempty_str(item.get("descripcion")) or not _is_frontmatter_safe(item["descripcion"]):
            errors.append(f"{loc}.descripcion: una línea, sin « #»")
        for field, minimum in (("cuando", 1), ("pasos", 1), ("resultado", 0)):
            if not _is_str_list(item.get(field, []), minimum):
                errors.append(f"{loc}.{field}: lista de textos" + (" (al menos uno)" if minimum else ""))
        errors += _resuelve(loc, item.get("resuelve"), problem_ids)
        if not item.get("resuelve"):
            warnings.append(f"{loc}: sin «resuelve» (¿qué problema atiende?)")

    phase_names: set[str] = set()
    for idx, item in enumerate(spec.get("proceso") or []):
        loc = f"proceso[{idx}]"
        if not isinstance(item, dict) or not isinstance(item.get("fase"), str) or not base.ID_VALIDO.match(item["fase"]):
            errors.append(f"{loc}.fase: kebab-case")
            continue
        if item["fase"] in phase_names:
            errors.append(f"{loc}: fase repetida «{item['fase']}»")
        phase_names.add(item["fase"])
        if not _is_nonempty_str(item.get("objetivo")):
            errors.append(f"{loc}.objetivo: obligatorio (texto)")
        for field, minimum in (("pasos", 1), ("criterio_salida", 1), ("entradas", 0)):
            if not _is_str_list(item.get(field, []), minimum):
                errors.append(f"{loc}.{field}: lista de textos" + (" (al menos uno)" if minimum else ""))
        errors += _resuelve(loc, item.get("resuelve"), problem_ids)
        cited = item.get("skills") or []
        if not _is_str_list(cited):
            errors.append(f"{loc}.skills: lista de nombres de skills")
        else:
            errors += [f"{loc}.skills: cita «{s}», que no está en «skills»" for s in cited if s not in skill_names]

    used_prefixes = _prefijos_usados(systems)
    cards = spec.get("fichas") or {}
    if not isinstance(cards, dict):
        errors.append("fichas: objeto {tipo: definición}")
        cards = {}
    for card_type, card_spec in cards.items():
        loc = f"fichas.{card_type}"
        if not base.ID_VALIDO.match(card_type) or not isinstance(card_spec, dict):
            errors.append(f"{loc}: tipo kebab-case con una definición (objeto)")
            continue
        prefix = card_spec.get("prefijo")
        if prefix is not None and (not naming.PREFIX_PATTERN.match(str(prefix)) or prefix in naming.STANDARD["prefijos_reservados"]):
            errors.append(f"{loc}.prefijo «{prefix}»: 3 letras mayúsculas, no reservadas")
        elif prefix in used_prefixes:
            errors.append(f"{loc}.prefijo «{prefix}»: ya lo usa {used_prefixes[prefix]}")
        if "secciones" in card_spec and not _is_str_list(card_spec["secciones"]):
            errors.append(f"{loc}.secciones: lista de títulos de sección")
    if "ajustes" in spec and not isinstance(spec["ajustes"], dict):
        errors.append("ajustes: objeto con valores por defecto")
    memories = spec.get("memorias")
    if memories is not None and (not isinstance(memories, dict) or not _is_str_list(memories.get("recordar"), 1) or not _is_str_list(memories.get("no_recordar"), 1)):
        errors.append("memorias: {recordar: al menos uno, no_recordar: al menos uno}")
    elif memories is None:
        warnings.append("memorias: sin «memorias»; memorias.uxyn.md saldrá con un texto genérico")
    for idx, example in enumerate(spec.get("ejemplos") or []):
        if not isinstance(example, dict) or not isinstance(example.get("nombre"), str) or not base.ID_VALIDO.match(example["nombre"]) or not all(_is_nonempty_str(example.get(k)) for k in ("titulo", "pedido", "recorrido", "resultado")):
            errors.append(f"ejemplos[{idx}]: {{nombre: kebab-case, titulo, pedido, recorrido, resultado}}")
    extra = spec.get("piezas_extra") or []
    if not _is_str_list(extra):
        errors.append("piezas_extra: lista de piezas")
    else:
        errors += [f"piezas_extra «{p}»: una de {', '.join(x for x in base.PIEZAS if x not in GENERATED_PIECES)}" for p in extra if p not in base.PIEZAS or p in GENERATED_PIECES]
    errors += _find_placeholders(spec)

    if not errors:
        covered = {r for item in (*(spec.get("proceso") or []), *(spec.get("skills") or [])) for r in item.get("resuelve") or []}
        if spec.get("proceso") or spec.get("skills"):
            warnings += [f"problemas: «{p}» no lo cubre ninguna fase ni skill" for p in sorted(problem_ids - covered)]
        else:
            warnings.append("sin «proceso» ni «skills»: el agente no tendrá pasos que seguir")
        selected = pieces_for_spec(spec)
        missing = [p for p in pieces.RECOMENDADAS.get(spec["familia"], ()) if p not in selected]
        if missing:
            warnings.append(f"piezas recomendadas para «{spec['familia']}» que faltan: {', '.join(missing)}")
    return {"errores": errors, "avisos": warnings}


# 1.x compatibility aliases
catalogo, entrada, esp, nomenclatura, piezas = catalog, entry, spec_mod, naming, pieces
FORMATO_SPEC, OCULTA, TEXTOS_OBLIGATORIOS, GENERADAS, NUCLEO = SPEC_FORMAT, HIDDEN_PREFIX, REQUIRED_TEXT_FIELDS, GENERATED_PIECES, CORE_FILES
LIMITES_POR_DEFECTO, PERMISOS_VACIOS, MEMORIAS_POR_DEFECTO, SIN_MARCADORES, AYUDA = DEFAULT_LIMITS, EMPTY_PERMISSIONS, DEFAULT_MEMORIES, NO_PLACEHOLDER_PREFIXES, SPEC_HELP
_texto, _textos, _marcadores, _frontmatter_seguro = _is_nonempty_str, _is_str_list, _find_placeholders, _is_frontmatter_safe
piezas_de, validar_spec = pieces_for_spec, validate_spec


def plantilla_spec(pid: str = "contratos-de-pago", familia: str = "proceso") -> dict:
    return spec_template(pid, family=familia)


from .generator_resolve import _resuelve, _prefijos_usados, _vinetas, _numeradas, _lista_fm, _sistema_md, _memorias_md, _readme, _limites_md, _permisos_md, _fase_md, _skill_md, _ficha_md, _ejemplo_md, _definicion_ficha, _escribir, _errores_finales, desde_spec, marcadores, pendientes  # noqa: E402, F401

