"""Generated entry block inside each system's `readme.uxyn.md`, derived from its manifest (`piezas`).

The block lives between sentinel markers; the rest of the README belongs to the author so the
entry instructions stay in sync when pieces are added or removed. `update_entry` also refreshes
the `permisos.uxyn.md` block (`uxyn_permisos`).
"""

from __future__ import annotations

from pathlib import Path

import specification as spec

base = spec.base
START_MARKER = "<!-- uxyngraphar:entrada:inicio -->"
END_MARKER = "<!-- uxyngraphar:entrada:fin -->"


def render_entry_block(manifest: dict) -> str:
    system_id = manifest["id"]
    pieces = set(manifest.get("piezas") or [])
    phrases = manifest.get("activacion") or [system_id]
    protocol_phrase = next((phrase for phrase in phrases if phrase != system_id), system_id)
    steps = [
        "Integridad: `python3 $P/scripts/uxyn/verificar-integridad.py`. Si falla, **detente y avisa**.",
        "Alcance: lee `$P/sistema.uxyn.md`. Si el pedido cae en «Fuera de alcance», dilo y propón el sistema indicado; no lo resuelvas aquí.",
        "Memorias: lee `$P/memorias.uxyn.md` y ejecuta `python3 $P/scripts/uxyn/memorias.py listar`. Aplica las vigentes; "
        "las propuestas son solo contexto. Lo que valga la pena recordar, propónlo con `memorias.py nueva` "
        "(queda «propuesta»); nunca las apruebes ni archives: eso lo hace la persona.",
        "Límites y permisos: lee `$P/limites.uxyn.md` (se cumplen en todo el trabajo) y `$P/permisos.uxyn.md`. "
        "No ejecutes las acciones de «Solo una persona» ni escribas o leas las rutas que excluye: "
        "detente y pídeselo a la persona.",
    ]
    if "proceso" in pieces:
        phases = " → ".join(f"`$P/proceso/{phase}.md`" for phase in manifest.get("proceso") or [])
        steps.append(f"Proceso, en orden: {phases}. Cada fase dice qué skills usar y cuándo está terminada.")
    if "skills" in pieces:
        steps.append("Skills: en `$P/skills/<nombre>/SKILL.md`; léelas cuando una fase las cite o el pedido encaje con su descripción.")
    references = [
        label for piece, label in (
            ("componentes", "`$P/COMPONENTES.md` (piezas que define)"),
            ("herramientas", "`$P/HERRAMIENTAS.md` (scripts)"),
            ("referencia", "`$P/referencia/` (guías)"),
            ("ejemplos", "`$P/ejemplos/` (casos resueltos)"),
        ) if piece in pieces
    ]
    if references:
        steps.append("Consulta cuando haga falta: " + ", ".join(references) + ".")
    if "andamiaje" in pieces:
        variants = ", ".join(f"`{variant}`" for variant in manifest.get("andamiaje") or {})
        steps.append(
            "Andamiaje: `python3 $P/scripts/uxyn/andamiar.py <variante> --nombre <nombre>` muestra lo que crearía; "
            f"con `--aplicar` lo crea sin sobrescribir. Variantes: {variants}."
        )
    work_step = f"Trabajo: escribe solo en `{base.CARPETA_TRABAJO}/{system_id}/`"
    if manifest.get("fichas"):
        work_step += " (fichas con `python3 $P/scripts/uxyn/fichas.py …`; memorias con `memorias.py`)"
    else:
        work_step += " (memorias con `python3 $P/scripts/uxyn/memorias.py …`)"
    steps.append(work_step + " y, en el código del proyecto, solo lo que el pedido pida.")
    checks = ", ".join(f"`python3 $P/{check}`" for check in manifest.get("verificaciones") or [])
    steps.append(f"Antes de terminar: {checks or 'sin verificaciones propias'}.")
    lines = [
        START_MARKER,
        f"Activado con «usa el sistema {system_id}» / «sigue el protocolo {protocol_phrase}» o por `{base.CARPETA_RAIZ}/flujo.uxyn.json`. "
        f"Rutas relativas a la raíz de la app. `P={base.CARPETA_SISTEMAS_DE_GOBERNANZA}/{system_id}`.",
        "",
        *(f"{index}. {step}" for index, step in enumerate(steps, 1)),
        "",
        "Sistema inmutable: ni la IA ni la persona lo editan dentro del repo; los cambios se hacen en el catálogo.",
        END_MARKER,
    ]
    return "\n".join(lines)


def with_entry_block(text: str, manifest: dict) -> str:
    """Return README content with the entry block updated between markers or placed after the title."""
    updated_block = render_entry_block(manifest)
    if START_MARKER in text and END_MARKER in text:
        before, _, rest = text.partition(START_MARKER)
        _, _, after = rest.partition(END_MARKER)
        return before + updated_block + after
    title, _, rest = text.partition("\n")
    return f"{title}\n\n{updated_block}\n" + (f"\n{rest.lstrip(chr(10))}" if rest.strip() else "")


def update_entry(folder: Path) -> bool:
    """Regenerate the README entry block and `permisos.uxyn.md`; return True if either changed."""
    import uxyn_permisos as permissions
    entry_path = Path(folder) / base.ENTRADA
    current = entry_path.read_text(encoding="utf-8")
    updated = with_entry_block(current, base.leer_manifiesto(folder))
    if updated != current:
        entry_path.write_text(updated, encoding="utf-8")
    permissions_changed = (Path(folder) / base.PERMISOS).is_file() and permissions.actualizar(folder)
    return updated != current or permissions_changed


def is_up_to_date(folder: Path) -> bool:
    entry_path = Path(folder) / base.ENTRADA
    text = entry_path.read_text(encoding="utf-8")
    return START_MARKER in text and with_entry_block(text, base.leer_manifiesto(folder)) == text


# 1.x compatibility aliases
esp = spec
INICIO = START_MARKER
FIN = END_MARKER
bloque = render_entry_block
con_bloque = with_entry_block
actualizar = update_entry
al_dia = is_up_to_date
