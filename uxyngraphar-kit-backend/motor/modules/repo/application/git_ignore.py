"""Per-project toggle for ignoring `.uxyngraphar/` in `.gitignore`.

Only manages its own sentinel block while preserving the rest of `.gitignore` and its line endings.
With `untrack=True`, runs `git rm -r --cached` so tracked files leave the index without deleting them on disk.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import generate

GITIGNORE_FILE = ".gitignore"
START_MARKER = "# >>> uxyngraphar (no subir a git: lo gestiona «uxyngraphar git»)"
END_MARKER = "# <<< uxyngraphar"


def _root_folder() -> str:
    return generate.base.CARPETA_RAIZ


def _render_block(newline: str) -> str:
    return newline.join([START_MARKER, f"/{_root_folder()}/", END_MARKER]) + newline


def _split_block(text: str) -> tuple[str, bool, str]:
    """Return `(text_without_block, had_block, newline)`."""
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)
    outside: list[str] = []
    inside = found = False
    for line in lines:
        stripped = line.strip()
        if not inside and stripped == START_MARKER:
            inside = found = True
            continue
        if inside:
            if stripped == END_MARKER:
                inside = False
            continue
        outside.append(line)
    if inside:  # unclosed block: leave file untouched
        return text, False, newline
    return "".join(outside), found, newline


def _is_git_repo(root: Path) -> bool:
    return (root / ".git").exists()


def _tracked_count(root: Path) -> int | None:
    """Return how many files inside `.uxyngraphar/` are tracked by git, or None if unavailable."""
    if not _is_git_repo(root) or not shutil.which("git"):
        return None
    try:
        proc = subprocess.run(
            ["git", "ls-files", "--", _root_folder()], cwd=root, capture_output=True, text=True,  # noqa: S607
            timeout=20, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return len([line for line in proc.stdout.splitlines() if line.strip()]) if proc.returncode == 0 else None


def status(root: Path) -> dict:
    """Return `{"ignorado", "git", "archivo", "carpeta", "seguidos"}` for panel and CLI display."""
    root = Path(root)
    gitignore = root / GITIGNORE_FILE
    text = gitignore.read_bytes().decode("utf-8", errors="replace") if gitignore.is_file() else ""
    _, found, _ = _split_block(text)
    return {
        "ignorado": found, "git": _is_git_repo(root), "archivo": GITIGNORE_FILE,
        "carpeta": _root_folder(), "seguidos": _tracked_count(root) if found else None,
    }


def set_ignored(root: Path, ignore: bool, untrack: bool = False) -> dict:
    """Add (`ignore=True`) or remove (`ignore=False`) the gitignore block idempotently."""
    root = Path(root)
    if not root.is_dir():
        raise ValueError(f"{root}: no es una carpeta")
    gitignore = root / GITIGNORE_FILE
    original = gitignore.read_bytes().decode("utf-8") if gitignore.is_file() else ""
    rest, found, newline = _split_block(original)
    if not found and START_MARKER in original:
        raise ValueError(f"{gitignore}: el bloque de uxyngraphar está incompleto (falta «{END_MARKER}»); arréglalo a mano")
    if ignore:
        updated = original if found else original + (newline if original and not original.endswith(("\n", "\r")) else "") + _render_block(newline)
    else:
        updated = rest
    changed = updated != original
    if changed:
        if updated:
            gitignore.write_text(updated, encoding="utf-8", newline="")
        else:
            gitignore.unlink(missing_ok=True)
    untracked = _untrack_folder(root) if (ignore and untrack) else 0
    return {**status(root), "cambiado": changed, "dejados_de_seguir": untracked}


def _untrack_folder(root: Path) -> int:
    count = _tracked_count(root) or 0
    if not count:
        return 0
    proc = subprocess.run(
        ["git", "rm", "-r", "--cached", "--quiet", "--", _root_folder()], cwd=root,  # noqa: S607
        capture_output=True, text=True, timeout=60, check=False,
    )
    if proc.returncode != 0:
        raise ValueError(f"git no pudo dejar de seguir {_root_folder()}/: {(proc.stderr or proc.stdout).strip()[:300]}")
    return count


# 1.x compatibility aliases
generar = generate
ARCHIVO, INICIO, FIN = GITIGNORE_FILE, START_MARKER, END_MARKER
estado = status


def cambiar(raiz: Path, ignorar: bool, dejar_de_seguir: bool = False) -> dict:
    return set_ignored(raiz, ignorar, untrack=dejar_de_seguir)
