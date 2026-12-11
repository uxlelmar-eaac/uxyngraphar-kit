"""Local governance systems catalog (`sistemas-de-gobernanza/<id>/`): list, create, edit, version, and build.

Editing a system happens only here. Each source system is self-contained; built = source + `integridad.uxyn.json`.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import entry
import kit_home
import naming
import specification as spec

base = spec.base
VERSION_LEVELS = ("mayor", "menor", "parche")
# Prefix added to naming-convention errors so they can be told apart from structure errors:
# structure blocks `instalar` and `publicar`; naming only blocks `publicar` (ESPECIFICACION §2.2).
NAMING_PREFIX = "nomenclatura: "


def gate_counts(errors: list[str]) -> dict[str, int]:
    """Count validation `errors` per publish gate: `estructura` (install+publish) and `nomenclatura` (publish)."""
    naming = sum(1 for err in errors or [] if err.startswith(NAMING_PREFIX))
    return {"estructura": len(errors or []) - naming, "nomenclatura": naming}


def is_installed_kit() -> bool:
    """Return True when running from an installed `versiones/X.Y.Z/` directory rather than the source repo."""
    return spec.KIT.parent.name == "versiones" and (spec.KIT / ".completa").is_file()


def catalog_dir(root: Path | None = None) -> Path:
    """Return the local catalog folder used by `create`, `generate from --apply`, Creator, and Workshop."""
    if root:
        return Path(root)
    home_dir = str(kit_home.carpeta())
    return Path(kit_home.ar.carpeta_catalogo_autor(home_dir, None if is_installed_kit() else str(spec.CATALOGO)))


def _systems(root: Path | None) -> dict[str, tuple[Path, dict]]:
    cat_fn = catalogo if catalogo is not _ORIG_CATALOG_DIR else catalog_dir
    cat_dir = cat_fn(root)
    if not cat_dir.is_dir():
        return {}
    # tiene_manifiesto migrates legacy sistema.json/README.md to *.uxyn.* before listing.
    return {
        folder.name: (folder, base.leer_manifiesto(folder))
        for folder in sorted(cat_dir.iterdir())
        if folder.is_dir() and not folder.name.startswith(("_", ".", "!")) and base.tiene_manifiesto(folder)
    }


def versions(root: Path | None = None) -> dict[str, str]:
    """Return the version of each catalog system without validating it (for comparison with installed)."""
    return {system_id: manifest.get("version", "?") for system_id, (_, manifest) in _systems(root).items()}


def list_systems(root: Path | None = None) -> list[dict]:
    """Return catalog manifests enriched with validation/naming `errores`, `avisos`, and `heredados`."""
    systems = _systems(root)
    name_checks = naming.revisar_catalogo(systems)
    result = []
    for system_id, (folder, manifest) in systems.items():
        errors, inherited = name_checks[system_id]
        manifest["errores"] = spec.validar_sistema(folder) + [f"{NAMING_PREFIX}{err}" for err in errors]
        manifest["avisos"] = spec.avisos_sistema(folder)
        manifest["heredados"] = inherited
        result.append(manifest)
    return result


def system_dir(system_id: str, root: Path | None = None) -> Path:
    if not base.ID_VALIDO.match(system_id):
        raise ValueError(f"id inválido «{system_id}»")
    cat_fn = catalogo if catalogo is not _ORIG_CATALOG_DIR else catalog_dir
    folder = cat_fn(root) / system_id
    if not base.tiene_manifiesto(folder):
        raise FileNotFoundError(f"el catálogo no tiene el sistema «{system_id}»")
    return folder


DEFAULT_PIECES_ON_CREATE = ("proceso", "skills", "herramientas", "plantillas", "referencia", "ejemplos", "pruebas", "cambios")
MINIMAL_PIECES = ("plantillas", "pruebas", "cambios")  # default tests (M-07)
PIECE_SEEDS = spec.PLANTILLA / "piezas"
MANIFEST_FRAGMENT = "manifiesto.json"


def _write_manifest(folder: Path, manifest: dict) -> None:
    (folder / base.MANIFIESTO).write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def _default_session_editor() -> str | None:
    """Return the local signed-in session user slug without hitting the network, or None."""
    try:
        import remote

        user = str((remote.sesion() or {}).get("usuario") or "").strip().lstrip("@")
    except (ImportError, OSError, ValueError):
        return None
    return user if user and base.ID_VALIDO.match(user) else None


def create_system(
    system_id: str,
    title: str,
    description: str = "",
    root: Path | None = None,
    family: str = "proceso",
    pieces: list[str] | tuple[str, ...] | None = None,
    editor: str | None = None,
) -> Path:
    """Create a new system (version 0.1.0) from `_base` plus requested `pieces` following NOMENCLATURA.md.

    Leaves `{{...}}` placeholders in the core files (`sistema.uxyn.md` and scope) until the author fills them.
    """
    selected_pieces = list(DEFAULT_PIECES_ON_CREATE if pieces is None else pieces)
    errors = naming.problemas_id(system_id) + naming.problemas_titulo(system_id, title)
    if family not in naming.NORMA["familias"]:
        errors.append(f"familia «{family}»: una de {', '.join(naming.NORMA['familias'])}")
    errors += [f"pieza «{piece}»: una de {', '.join(base.PIEZAS)}" for piece in selected_pieces if piece not in base.PIEZAS]
    publisher: str | None = None
    if editor is not None:
        publisher = editor.strip().lstrip("@")
        if publisher and not base.ID_VALIDO.match(publisher):
            errors.append(f"editor inválido «{publisher}»")
    else:
        publisher = _default_session_editor()
    systems = _systems(root)
    errors += [
        f"id «{system_id}»: choca con «{other}» (uno es prefijo del otro)"
        for other in systems
        if other != system_id and (other.startswith(system_id + "-") or system_id.startswith(other + "-"))
    ]
    if errors:
        raise ValueError("; ".join(errors))
    cat_fn = catalogo if catalogo is not _ORIG_CATALOG_DIR else catalog_dir
    folder = cat_fn(root) / system_id
    if folder.exists():
        raise FileExistsError(f"ya existe {folder}")
    shutil.copytree(spec.PLANTILLA, folder, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "piezas"))
    try:
        manifest = base.leer_manifiesto(folder)
        rest = {k: v for k, v in manifest.items() if k not in ("id", "titulo", "descripcion", "familia", "editor", "activacion")}
        _write_manifest(
            folder,
            {
                "manifiesto_formato": manifest["manifiesto_formato"],
                "id": system_id,
                "version": manifest["version"],
                "titulo": title,
                "descripcion": description or title,
                "familia": family,
                **({"editor": publisher} if publisher else {}),
                **rest,
                "activacion": [system_id, system_id.replace("-", " ")],
            },
        )
        for filename in (base.ENTRADA, base.DESCRIPCION, base.MEMORIAS, base.LIMITES, base.PERMISOS):
            file_path = folder / filename
            file_path.write_text(
                file_path.read_text(encoding="utf-8").replace("{{titulo}}", title).replace("{{id}}", system_id),
                encoding="utf-8",
            )
        used_prefixes = {
            card.get("prefijo")
            for _, other_manifest in systems.values()
            for card in other_manifest.get("fichas", {}).values()
        }
        add_fn = _agregar_pieza if _agregar_pieza is not _ORIG_ADD_PIECE else _add_piece
        for piece in selected_pieces:
            add_fn(folder, piece, used_prefixes)
        entry.update_entry(folder)
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)  # avoid partial leftovers so retries do not hit FileExistsError
        raise
    return folder


def _reject_core_piece(piece: str) -> None:
    if piece == "limites":
        raise ValueError(f"«limites» ya no es una pieza: {base.LIMITES} es parte del núcleo de todo sistema")


def _add_piece(folder: Path, piece: str, used_prefixes: set | None = None) -> None:
    manifest = base.leer_manifiesto(folder)
    _reject_core_piece(piece)
    if piece not in base.PIEZAS:
        raise ValueError(f"pieza «{piece}»: una de {', '.join(base.PIEZAS)}")
    if piece in (manifest.get("piezas") or []) or (folder / base.PIEZAS[piece]).exists():
        raise FileExistsError(f"{manifest['id']}: ya tiene la pieza «{piece}»")
    seed_dir = PIECE_SEEDS / piece
    for src_path in sorted(seed_dir.rglob("*")):
        rel_path = src_path.relative_to(seed_dir)
        if src_path.is_file() and rel_path.as_posix() != MANIFEST_FRAGMENT and not base.IGNORAR.search(rel_path.as_posix()):
            dst_path = folder / rel_path
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            content = src_path.read_text(encoding="utf-8")
            dst_path.write_text(
                content.replace("{{version}}", manifest["version"]) if piece == "cambios" else content,
                encoding="utf-8",
            )
    fragment = (
        json.loads((seed_dir / MANIFEST_FRAGMENT).read_text(encoding="utf-8"))
        if (seed_dir / MANIFEST_FRAGMENT).is_file()
        else {}
    )
    if piece == "plantillas":
        card_type = naming.singular(manifest["id"].split("-")[0])
        (card,) = fragment["fichas"].values()
        card.update(
            prefijo=naming.proponer_prefijo(manifest["id"], used_prefixes or set()),
            plantilla=f"plantillas/{card_type}.md",
        )
        (folder / "plantillas" / "ficha.md").rename(folder / "plantillas" / f"{card_type}.md")
        fragment = {"fichas": {card_type: card}}
    piece_order = list(base.PIEZAS)
    manifest["piezas"] = sorted([*(manifest.get("piezas") or []), piece], key=piece_order.index)
    for key, value in fragment.items():
        manifest.setdefault(key, value)
    _write_manifest(folder, manifest)


def add_piece(system_id: str, piece: str, root: Path | None = None) -> list[str]:
    """Add a standard piece from `_base` (with placeholders) and return the resulting validation errors."""
    folder = system_dir(system_id, root)
    used_prefixes = {
        card.get("prefijo")
        for other_id, (_, other_manifest) in _systems(root).items()
        if other_id != system_id
        for card in other_manifest.get("fichas", {}).values()
    }
    _add_piece(folder, piece, used_prefixes)
    entry.update_entry(folder)
    return spec.validar_sistema(folder)


def remove_piece(system_id: str, piece: str, root: Path | None = None) -> list[str]:
    """Remove a piece (its path and manifest entry) and return the resulting validation errors."""
    folder = system_dir(system_id, root)
    manifest = base.leer_manifiesto(folder)
    _reject_core_piece(piece)
    if piece not in (manifest.get("piezas") or []):
        raise ValueError(f"{system_id}: no tiene la pieza «{piece}»")
    if piece == "plantillas" and manifest.get("fichas"):
        raise ValueError(f"{system_id}: «fichas» usa plantillas/; quita los tipos de ficha del manifiesto antes")
    piece_path = folder / base.PIEZAS[piece]
    if piece_path.is_dir():
        shutil.rmtree(piece_path)
    elif piece_path.exists():
        piece_path.unlink()
    manifest["piezas"] = [item for item in manifest["piezas"] if item != piece]
    if piece in ("proceso", "andamiaje"):
        manifest.pop(piece, None)
    _write_manifest(folder, manifest)
    entry.update_entry(folder)
    return spec.validar_sistema(folder)


MAX_BINARY_PREVIEW_BYTES = 3 * 1024 * 1024
IMAGE_MIME_TYPES = {
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
    ".webp": "image/webp", ".svg": "image/svg+xml", ".ico": "image/x-icon", ".bmp": "image/bmp",
}
DEFAULT_VERSION_NOTE = "Describe aquí qué cambió en esta versión."

# 1.x compatibility aliases
esp = spec
NIVELES = VERSION_LEVELS
PIEZAS_AL_CREAR = DEFAULT_PIECES_ON_CREATE
PIEZAS_MINIMAS = MINIMAL_PIECES
SEMILLAS = PIECE_SEEDS
FRAGMENTO = MANIFEST_FRAGMENT
MAX_VISTA_BINARIO = MAX_BINARY_PREVIEW_BYTES
IMAGENES = IMAGE_MIME_TYPES
NOTA_POR_DEFECTO = DEFAULT_VERSION_NOTE
kit_instalado = is_installed_kit
catalogo = catalog_dir
_ORIG_CATALOG_DIR = catalog_dir
_sistemas = _systems
_escribir_manifiesto = _write_manifest
_agregar_pieza = _add_piece
_ORIG_ADD_PIECE = _add_piece
versiones = versions
listar = list_systems
carpeta = system_dir
agregar_pieza = add_piece
quitar_pieza = remove_piece
prefijo_nomenclatura = NAMING_PREFIX
conteo_compuertas = gate_counts


def crear(
    pid: str,
    titulo: str,
    descripcion: str = "",
    raiz: Path | None = None,
    familia: str = "proceso",
    piezas: list[str] | tuple[str, ...] | None = None,
    editor: str | None = None,
) -> Path:
    return create_system(pid, titulo, description=descripcion, root=raiz, family=familia, pieces=piezas, editor=editor)


from .catalog_normalize import normalizar_extensiones, indice_sistema, declarar_extension, completitud, _ruta_segura, archivos, leer_archivo, abrir_archivo, abrir_en, reloj, reloj_en, guardar_archivo, borrar_archivo, _protegido, renombrar_archivo, borrar_carpeta_de_sistema, anotar_version, versionar, sincronizar_comun, construir  # noqa: E402, F401

