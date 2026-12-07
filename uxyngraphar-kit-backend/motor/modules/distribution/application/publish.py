#!/usr/bin/env python3
"""Generate release artifacts for uxyngraphar (uploaded by `.github/workflows/publicar.yml`).

Creates in `--salida`:
  uxyngraphar-X.Y.Z.zip       `motor/`, `governance-systems/_base/`, `locales/`, `uxyngraphar-kit-frontend/`, and `ARCHIVOS.sha256`.
  instalar-uxyngraphar.py     standalone ASCII Python 3.6 one-line installer with fixed version.
  SHA256SUMS                  SHA-256 checksums for the zip and standalone installer.
With `--artefactos`, also builds `sistemas/<id>-<version>.zip` and `sistemas/fichas.json`.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import io
import json
import re
import sys
import tempfile
import tokenize
import zipfile
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parents[3]
BACKEND_DIR = ENGINE_DIR.parent          # uxyngraphar-kit-backend/ (motor, catálogo, locales, herramientas)
KIT_ROOT = BACKEND_DIR.parent            # raíz del repo (también raíz de cada versión instalada)
FRONTEND_DIR = "uxyngraphar-kit-frontend"
EXCLUDED_DIRS = {
    "__pycache__", ".decisiones", ".atl", "dist", ".git", ".mypy_cache", ".ruff_cache",
    "cobertura-html", ".uxyngraphar", ".claude", ".cursor", ".github",
}
EXCLUDED_PATHS = ("motor/pruebas/", "motor/tests/")
FIXED_TIMESTAMP = (1980, 1, 1, 0, 0, 0)
MANIFEST_HASHES_FILE = "ARCHIVOS.sha256"
REPO_ONLY_BLOCK = re.compile(r"^# <solo-repositorio>.*?^# </solo-repositorio>[^\n]*\n", re.M | re.S)


class PublishError(Exception):
    pass


def check_version(tag: str) -> str:
    engine_dir = MOTOR if MOTOR != _ORIG_ENGINE_DIR else ENGINE_DIR
    version = (engine_dir / "VERSION").read_text(encoding="utf-8").strip()
    if not re.match(r"^\d+\.\d+\.\d+$", version):
        raise PublishError(f"Versión no válida en VERSION: {version}")
    if tag and tag != f"v{version}":
        raise PublishError(f"La etiqueta {tag} no coincide con VERSION ({version}). Etiqueta v{version} o corrige VERSION.")
    if f"## {version}\n" not in (engine_dir / "CHANGELOG.md").read_text(encoding="utf-8"):
        raise PublishError(f"CHANGELOG.md no tiene la entrada «## {version}».")
    return version


def check_catalog() -> None:
    engine_dir = MOTOR if MOTOR != _ORIG_ENGINE_DIR else ENGINE_DIR
    sys.path.insert(0, str(engine_dir))
    import path_motor  # noqa: F401
    import catalog
    invalid = {m["id"]: m["errores"] for m in catalog.list_systems() if m["errores"]}
    if invalid:
        raise PublishError(f"Sistemas del catálogo que no validan: {invalid}")


def _is_catalog_system(rel_path: str) -> bool:
    """Return True for `governance-systems/<id>/...` (excluding `_base`), which ship separately."""
    parts = rel_path.split("/")
    return len(parts) > 2 and parts[0] in ("sistemas-de-gobernanza", "governance-systems") and parts[1] != "_base"


def _is_publishable(rel_path: str) -> bool:
    top = rel_path.split("/", 1)[0]
    if top not in ("motor", "governance-systems", "sistemas-de-gobernanza", "locales", FRONTEND_DIR):
        return False
    if any(rel_path.startswith(prefix) for prefix in EXCLUDED_PATHS):
        return False
    return not _is_catalog_system(rel_path)


def publish_arcname(rel_path: str) -> str:
    """Zip arcname for a repo file: the backend folder prefix is flattened so installed versions keep `motor/` at their root."""
    if rel_path.startswith(BACKEND_DIR.name + "/"):
        return rel_path[len(BACKEND_DIR.name) + 1:]
    return rel_path


def publishable_files() -> list[Path]:
    kit_root = SPANISH if SPANISH != _ORIG_KIT_ROOT else KIT_ROOT
    return sorted(
        path for path in kit_root.rglob("*")
        if path.is_file()
        and not (set(path.relative_to(kit_root).parts) & EXCLUDED_DIRS)
        and path.suffix != ".pyc"
        and _is_publishable(publish_arcname(path.relative_to(kit_root).as_posix()))
    )


def build_zip(version: str, destination: Path) -> Path:
    kit_root = SPANISH if SPANISH != _ORIG_KIT_ROOT else KIT_ROOT
    root_prefix = f"uxyngraphar-{version}/"
    output = destination / f"uxyngraphar-{version}.zip"
    digests = []
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in publishable_files():
            rel_path = publish_arcname(path.relative_to(kit_root).as_posix())
            data = path.read_bytes()
            digests.append(f"{hashlib.sha256(data).hexdigest()}  {rel_path}\n")
            info = zipfile.ZipInfo(root_prefix + rel_path, FIXED_TIMESTAMP)
            info.external_attr = (0o755 if path.suffix == ".py" else 0o644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
        info = zipfile.ZipInfo(root_prefix + MANIFEST_HASHES_FILE, FIXED_TIMESTAMP)
        info.external_attr = 0o644 << 16
        info.compress_type = zipfile.ZIP_DEFLATED
        archive.writestr(info, "".join(digests).encode("utf-8"))
    return output


def to_ascii(code: str) -> str:
    """Escape non-ASCII characters as `\\uXXXX` inside normal strings and comments only."""
    for tok in tokenize.generate_tokens(io.StringIO(code).readline):
        if tok.string.isascii():
            continue
        tok_name = tokenize.tok_name[tok.type]
        if tok_name not in ("STRING", "COMMENT", "FSTRING_MIDDLE"):
            raise PublishError(f"línea {tok.start[0]}: carácter no ASCII fuera de una cadena o comentario")
        prefix = re.match(r"[rRbBuUfF]*", tok.string)
        if tok_name == "STRING" and prefix is not None and "r" in prefix.group(0).lower():
            raise PublishError(f"línea {tok.start[0]}: cadena r\"...\" con acentos (no se puede escapar)")
    return "".join(ch if ord(ch) < 128 else (f"\\u{ord(ch):04x}" if ord(ch) <= 0xFFFF else f"\\U{ord(ch):08x}") for ch in code)


def _concat_installer(dist_dir: Path, names: list[str]) -> str:
    parts = []
    for name in names:
        path = dist_dir / name
        if not path.is_file():
            raise PublishError(f"Falta {name} en motor/distribucion/")
        parts.append(REPO_ONLY_BLOCK.sub("", path.read_text(encoding="utf-8")))
    return "\n\n".join(parts)


def build_installer(version: str, destination: Path) -> Path:
    engine_dir = MOTOR if MOTOR != _ORIG_ENGINE_DIR else ENGINE_DIR
    dist_dir = engine_dir / "distribucion"
    part1 = _concat_installer(dist_dir, ["arranque_descarga.py", "arranque_descarga_red.py", "arranque_descarga_versiones.py"])
    shortcuts_src = (dist_dir / "accesos.py").read_text(encoding="utf-8")
    part2 = _concat_installer(dist_dir, ["arranque_path.py", "arranque_activar.py", "arranque.py"])
    if part1.count('VERSION = "__VERSION__"') != 1:
        raise PublishError('arranque_descarga.py debe contener exactamente una vez: VERSION = "__VERSION__"')
    if len(REPO_ONLY_BLOCK.findall(shortcuts_src)) != 1:
        raise PublishError("accesos.py debe tener exactamente un bloque <solo-repositorio>")
    if len(REPO_ONLY_BLOCK.findall((dist_dir / "arranque.py").read_text(encoding="utf-8"))) != 1:
        raise PublishError("arranque.py debe tener exactamente un bloque <solo-repositorio>")
    code = part1.replace('VERSION = "__VERSION__"', f'VERSION = "{version}"') + "\n\n" + REPO_ONLY_BLOCK.sub("", shortcuts_src) + "\n\n" + part2
    inst_strings = {}
    for lang_code in ("es", "en"):
        locale_path = BACKEND_DIR / "locales" / lang_code / "installer.json"
        if locale_path.is_file():
            inst_strings[lang_code] = json.loads(locale_path.read_text(encoding="utf-8"))
    if inst_strings and "INSTALLER_STRINGS = {}  # __INSTALLER_STRINGS__" in code:
        code = code.replace(
            "INSTALLER_STRINGS = {}  # __INSTALLER_STRINGS__",
            "INSTALLER_STRINGS = " + json.dumps(inst_strings, ensure_ascii=True, sort_keys=True),
            1,
        )
    code = to_ascii(code)
    ast.parse(code, feature_version=(3, 6))
    if not code.rstrip().endswith("sys.exit(main())"):
        raise PublishError("el instalador debe terminar llamando a main() en su última línea")
    output = destination / "instalar-uxyngraphar.py"
    output.write_bytes(code.encode("ascii"))
    return output


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_artifacts(destination: Path) -> list[Path]:
    """Build per-system artifact zips and `sistemas/fichas.json` for catalog publishing."""
    engine_dir = MOTOR if MOTOR != _ORIG_ENGINE_DIR else ENGINE_DIR
    sys.path.insert(0, str(engine_dir))
    import path_motor  # noqa: F401
    import artifact
    import catalog
    out_dir = destination / "sistemas"
    out_dir.mkdir(parents=True, exist_ok=True)
    zips, entries = [], []
    for manifest in catalog.list_systems():
        archive = artifact.pack_system(manifest["id"], out_dir)
        artifact.read_artifact(archive)
        with tempfile.TemporaryDirectory() as tmp:
            entries.append(artifact.index_entry(artifact.unpack_artifact(archive, Path(tmp)), artifact.sha256_of(archive), archive.stat().st_size))
        zips.append(archive)
    index_path = out_dir / "fichas.json"
    index_path.write_text(json.dumps({"formato": 1, "sistemas": entries}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return zips + [index_path]


def publish_release(destination: Path, tag: str = "", artifacts: bool = False) -> list[Path]:
    version = check_version(tag)
    check_catalog()
    destination.mkdir(parents=True, exist_ok=True)
    files = [build_zip(version, destination), build_installer(version, destination)]
    sums_path = destination / "SHA256SUMS"
    sums_path.write_text("".join(f"{sha256(item)}  {item.name}\n" for item in files), encoding="ascii", newline="\n")
    return files + [sums_path] + (build_artifacts(destination) if artifacts else [])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--salida", default="dist")
    parser.add_argument("--etiqueta", default="", help="etiqueta de git (vX.Y.Z); debe coincidir con VERSION")
    parser.add_argument("--artefactos", action="store_true", help="también el zip de cada sistema en <salida>/sistemas/")
    args = parser.parse_args(argv)
    try:
        for file_path in publish_release(Path(args.salida).resolve(), args.etiqueta, args.artefactos):
            print(f"{file_path}  ({file_path.stat().st_size} bytes)")
    except PublishError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


# 1.x compatibility aliases
MOTOR, _ORIG_ENGINE_DIR = ENGINE_DIR, ENGINE_DIR
SPANISH, _ORIG_KIT_ROOT = KIT_ROOT, KIT_ROOT
EXCLUIR_DIRS, EXCLUIR_RUTAS, FECHA_FIJA = EXCLUDED_DIRS, EXCLUDED_PATHS, FIXED_TIMESTAMP
ARCHIVOS, BLOQUE_REPO = MANIFEST_HASHES_FILE, REPO_ONLY_BLOCK
ErrorPublicacion = PublishError
comprobar_version, comprobar_catalogo, archivos_publicables = check_version, check_catalog, publishable_files
construir_zip, a_ascii, construir_instalador, construir_artefactos = build_zip, to_ascii, build_installer, build_artifacts


def publicar(destino: Path, etiqueta: str = "", artefactos: bool = False) -> list[Path]:
    return publish_release(destino, tag=etiqueta, artifacts=artefactos)


if __name__ == "__main__":
    raise SystemExit(main())
