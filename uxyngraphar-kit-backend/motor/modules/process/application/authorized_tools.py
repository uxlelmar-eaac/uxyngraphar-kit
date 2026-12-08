"""Authorized project shortcuts HER-* / PRO-* (motor process core)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import cards, work_paths as wp


def _pro_template(pro_id: str, title: str, scope: str) -> str:
    return f"""---
id: {pro_id}
titulo: {title}
estado: propuesta
alcance: {scope or "—"}
creado: {cards.today_iso()}
actualizado: {cards.today_iso()}
---

# {title}

## Alcance

{scope.strip() or "{{{{qué atajo autoriza esta herramienta}}}}"}

## Anclas

- `ruta` — {{{{archivo o comando permitido}}}}

## Fuera de alcance

- {{{{qué no cubre}}}}

## Cómo usar

{{{{pedido típico / flags}}}}
"""


def propose(
    app_root: Path,
    title: str,
    *,
    scope: str = "",
    slug: str | None = None,
    body: str | None = None,
) -> dict[str, Any]:
    wp.ensure_layout(app_root)
    slug = cards.slugify(slug or title)
    pro_id = f"{wp.PRO_PREFIX}-{cards.today_stamp()}-{slug}"
    path = wp.tools_propuestas(app_root) / f"{pro_id}.md"
    if path.exists():
        raise FileExistsError(f"Ya existe {pro_id}")
    text = body if body is not None else _pro_template(pro_id, title.strip() or pro_id, scope)
    if body is not None and not text.startswith("---"):
        meta = {"id": pro_id, "titulo": title, "estado": "propuesta", "alcance": scope or "—", "creado": cards.today_iso()}
        cards.write_card(path, meta, text)
    else:
        path.write_text(text if text.startswith("---") else _pro_template(pro_id, title, scope), encoding="utf-8")
    _touch(app_root)
    return {"id": pro_id, "ruta": str(path), "estado": "propuesta"}


def promote(app_root: Path, pro_id: str, *, human: bool = False) -> dict[str, Any]:
    if not human:
        raise ValueError("Promover PRO→HER requiere --humano.")
    path = cards.find_card(wp.tools_root(app_root), pro_id)
    meta, body = cards.read_card(path)
    if not str(meta.get("id", "")).startswith(wp.PRO_PREFIX):
        # allow path under propuestas/
        pass
    her_id = pro_id.replace(wp.PRO_PREFIX, wp.HER_PREFIX, 1) if pro_id.startswith(wp.PRO_PREFIX) else f"{wp.HER_PREFIX}-{pro_id}"
    meta["id"] = her_id
    meta["estado"] = "vigente"
    dest = wp.tools_vigentes(app_root) / f"{her_id}.md"
    if path.exists():
        path.unlink()
    cards.write_card(dest, meta, body)
    _touch(app_root)
    return {"id": her_id, "estado": "vigente", "ruta": str(dest), "from": pro_id}


def retire(app_root: Path, her_id: str, *, human: bool = False) -> dict[str, Any]:
    if not human:
        raise ValueError("Retirar HER requiere --humano.")
    path = cards.find_card(wp.tools_vigentes(app_root), her_id)
    meta, body = cards.read_card(path)
    meta["estado"] = "retirada"
    dest_dir = wp.tools_root(app_root) / "retiradas"
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / path.name
    path.unlink()
    cards.write_card(dest, meta, body)
    _touch(app_root)
    return {"id": her_id, "estado": "retirada", "ruta": str(dest)}


def list_tools(app_root: Path) -> dict[str, list[dict[str, str]]]:
    wp.ensure_layout(app_root)
    vigentes = []
    for path in sorted(wp.tools_vigentes(app_root).glob("HER-*.md")):
        meta, _ = cards.read_card(path)
        vigentes.append({"id": meta.get("id") or path.stem, "titulo": meta.get("titulo") or "", "alcance": meta.get("alcance") or "", "ruta": str(path)})
    propuestas = []
    for path in sorted(wp.tools_propuestas(app_root).glob("PRO-*.md")):
        meta, _ = cards.read_card(path)
        propuestas.append({"id": meta.get("id") or path.stem, "titulo": meta.get("titulo") or "", "alcance": meta.get("alcance") or "", "ruta": str(path)})
    return {"vigentes": vigentes, "propuestas": propuestas}


def match_request(app_root: Path, texto: str) -> dict[str, Any] | None:
    """Return best HER whose alcance/title keywords appear in texto, or None."""
    text = (texto or "").lower()
    best = None
    best_score = 0
    for path in sorted(wp.tools_vigentes(app_root).glob("HER-*.md")):
        meta, body = cards.read_card(path)
        blob = f"{meta.get('titulo', '')} {meta.get('alcance', '')} {body}".lower()
        tokens = [t for t in cards.slugify(meta.get("titulo") or path.stem).split("-") if len(t) > 2]
        score = sum(1 for t in tokens if t in text)
        for word in (meta.get("alcance") or "").lower().replace(",", " ").split():
            if len(word) > 3 and word in text:
                score += 1
        if score > best_score:
            best_score = score
            best = {
                "id": meta.get("id") or path.stem,
                "titulo": meta.get("titulo") or "",
                "alcance": meta.get("alcance") or "",
                "ruta": str(path),
                "score": score,
                "contexto": body.strip()[:3000],
            }
    if best and best_score > 0:
        return best
    return None


def _touch(app_root: Path) -> None:
    try:
        from . import inbox, session_state

        session_state.refresh(app_root)
        inbox.refresh(app_root)
    except Exception:
        pass


proponer, promover, retirar, listar, encajar = propose, promote, retire, list_tools, match_request
