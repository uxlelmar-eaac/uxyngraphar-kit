"""Shared frontmatter helpers for process-core cards (INS/PRE/HER/ARE/PLN)."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

_FRONT = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)


def today_stamp() -> str:
    return date.today().strftime("%Y%m%d")


def today_iso() -> str:
    return date.today().isoformat()


def slugify(text: str) -> str:
    raw = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return raw[:48] or "item"


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    match = _FRONT.match(text)
    if not match:
        return {}, text
    meta: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip().strip('"').strip("'")
    return meta, text[match.end():]


def dump_frontmatter(meta: dict[str, str], body: str) -> str:
    meta = dict(meta)
    meta.setdefault("actualizado", today_iso())
    lines = ["---"]
    preferred = (
        "id", "titulo", "estado", "acto", "plan_id", "paso", "area",
        "paso_actual", "perfil_ejecutor", "alcance", "creado", "actualizado",
    )
    seen: set[str] = set()
    for key in preferred:
        if key in meta and meta[key] != "":
            lines.append(f"{key}: {meta[key]}")
            seen.add(key)
    for key, value in meta.items():
        if key in seen:
            continue
        lines.append(f"{key}: {value}")
    lines.append("---")
    body = body if body.startswith("\n") else "\n" + body
    if not body.endswith("\n"):
        body += "\n"
    return "\n".join(lines) + body


def read_card(path: Path) -> tuple[dict[str, str], str]:
    return parse_frontmatter(path.read_text(encoding="utf-8"))


def write_card(path: Path, meta: dict[str, str], body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump_frontmatter(meta, body), encoding="utf-8")


def find_card(root: Path, card_id: str, pattern: str = "*.md") -> Path:
    matches = list(root.rglob(f"{card_id}.md")) if not pattern.startswith(card_id) else list(root.rglob(pattern))
    if not matches:
        matches = [p for p in root.rglob("*.md") if p.stem == card_id]
    if not matches:
        raise FileNotFoundError(f"Ficha no encontrada: {card_id}")
    return matches[0]


def move_card(path: Path, dest_dir: Path) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / path.name
    if dest.resolve() != path.resolve():
        if dest.exists():
            dest.unlink()
        path.replace(dest)
    return dest
