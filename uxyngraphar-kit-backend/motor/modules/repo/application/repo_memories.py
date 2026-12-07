"""Project memories viewed from the engine (panel and CLI) under `.uxyngraphar/trabajo/<id>/memorias/`.

Callers are authenticated humans, so they may create active memories, approve agent proposals, and archive them.
"""

from __future__ import annotations

from pathlib import Path

import generate
import repo
import specification as spec
import uxyn_memorias as memories_mod

base = spec.base


def _system_dir(app_root: Path, system_id: str) -> Path:
    folder = repo.carpeta_instalada(Path(app_root), system_id)
    if not (folder / base.MANIFIESTO).is_file():
        raise FileNotFoundError(f"«{system_id}» no está instalado")
    return folder


def _memory_payload(memory: memories_mod.Memoria, work_dir: Path) -> dict:
    return {
        "id": memory.id, "status": memory.status, "autor": memory.autor, "fecha": memory.fecha,
        "valida_hasta": memory.valida_hasta, "titulo": memory.titulo, "caducada": memories_mod.caducada(memory),
        "ruta": memory.ruta.resolve().relative_to(work_dir.resolve()).as_posix(),
        "contenido": memory.ruta.read_text(encoding="utf-8"),
    }


def list_memories(app_root: Path) -> list[dict]:
    """Return memories per installed system along with the count of pending agent proposals."""
    app_root = Path(app_root)
    result = []
    for manifest in generate.instalados(app_root):
        system_dir = repo.carpeta_instalada(app_root, manifest["id"])
        work_dir = app_root / base.CARPETA_TRABAJO
        items = [_memory_payload(mem, work_dir) for mem in memories_mod.listar(system_dir)]
        result.append({
            "id": manifest["id"], "titulo": manifest.get("titulo", manifest["id"]),
            "memorias": items, "propuestas": sum(1 for item in items if item["status"] == "propuesta"),
        })
    return result


def pending_proposals(app_root: Path) -> int:
    """Return total agent-proposed memories waiting for human approval or archiving."""
    return sum(item["propuestas"] for item in list_memories(app_root))


def create_memory(
    app_root: Path,
    system_id: str,
    slug: str,
    title: str,
    text: str = "",
    reason: str = "",
    source: str = "",
    valid_until: str | None = None,
) -> str:
    path = memories_mod.crear(
        _system_dir(app_root, system_id), slug, title, text, reason, source or "panel", valid_until or None,
        por_humano=True, persona_verificada=True,
    )
    return memories_mod.leer(path).id


def approve_memory(app_root: Path, system_id: str, memory_id: str) -> str:
    memories_mod.cambiar_estado(_system_dir(app_root, system_id), memory_id, "vigente", por_humano=True, persona_verificada=True)
    return memory_id


def archive_memory(app_root: Path, system_id: str, memory_id: str) -> str:
    memories_mod.cambiar_estado(_system_dir(app_root, system_id), memory_id, "archivada", por_humano=True, persona_verificada=True)
    return memory_id


# 1.x compatibility aliases
esp, generar, memorias = spec, generate, memories_mod
listar, propuestas, aprobar, archivar = list_memories, pending_proposals, approve_memory, archive_memory


def crear(
    raiz_app: Path, pid: str, slug: str, titulo: str, texto: str = "", motivo: str = "", fuente: str = "",
    valida_hasta: str | None = None,
) -> str:
    return create_memory(raiz_app, pid, slug, titulo, text=texto, reason=motivo, source=fuente, valid_until=valida_hasta)
