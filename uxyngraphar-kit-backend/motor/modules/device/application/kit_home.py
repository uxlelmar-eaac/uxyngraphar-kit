"""Local uxyngraphar home directory (`~/.uxyngraphar-local` or `UXYNGRAPHAR_HOME`) and JSON migrations."""
from __future__ import annotations

import errno
import json
import os
import sys
from pathlib import Path

DIST_DIR = Path(__file__).resolve().parents[3] / "distribucion"
if str(DIST_DIR) not in sys.path:
    sys.path.insert(0, str(DIST_DIR))

import arranque as ar  # noqa: E402

FORMAT_FILE = "casa.json"
FORMATO_CASA = 4
HOME_FORMAT = FORMATO_CASA


def home_dir() -> Path:
    return Path(ar.carpeta_home())


def read_json(name: str, default):
    try:
        return json.loads((home_dir() / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def private_dir() -> Path:
    """Return home directory with owner-only permissions (0700 on POSIX)."""
    folder = home_dir()
    folder.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        os.chmod(folder, 0o700)
    return folder


def write_json(name: str, data, private: bool = False) -> Path:
    """Atomically write JSON into home; `private=True` enforces 0600 file in 0700 dir."""
    if private:
        private_dir()
    path = home_dir() / name
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    if private and os.name != "nt":
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        os.chmod(tmp, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    else:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)
    return path


def current_format() -> int:
    """Return current home data format version (0 if `casa.json` is absent)."""
    data = read_json(FORMAT_FILE, {})
    val = data.get("formato", 0) if isinstance(data, dict) else 0
    return val if isinstance(val, int) and val >= 0 else 0


def _to_1() -> None:
    """Format 1: normalize proyectos.json to {'proyectos': [paths]}."""
    data = read_json("proyectos.json", None)
    if data is None:
        return
    paths = data.get("proyectos", []) if isinstance(data, dict) else data if isinstance(data, list) else []
    write_json("proyectos.json", {"proyectos": [p for p in paths if isinstance(p, str)]})


def _to_2() -> None:
    """Format 2: rename 'paquetes' key to 'sistemas' in saved flows."""
    flows_dir = home_dir() / "flujos"
    for path in sorted(flows_dir.glob("*.json")) if flows_dir.is_dir() else []:
        data = read_json(f"flujos/{path.name}", None)
        if isinstance(data, dict) and "paquetes" in data and "sistemas" not in data:
            data["sistemas"] = data.pop("paquetes")
            write_json(f"flujos/{path.name}", data)


def _migrate_tree(root: Path, *, restore_readonly: bool = False) -> None:
    import specification as spec  # noqa: PLC0415
    import repo  # noqa: PLC0415

    if not root.is_dir():
        return
    for folder in sorted(root.iterdir()):
        if folder.is_dir() and not folder.name.startswith(("_", ".", "!")):
            spec.base.migrar_nucleo(folder)
            if restore_readonly:
                repo.solo_lectura(folder)


def _to_3() -> None:
    """Format 3: migrate catalog, trash, and installed systems to `.uxyn.*` filenames."""
    _migrate_tree(Path(ar.carpeta_catalogo_autor(str(home_dir()))))
    trash = home_dir() / "papelera"
    if trash.is_dir():
        for entry in sorted(trash.iterdir()):
            if entry.is_dir():
                _migrate_tree(entry)
    data = read_json("proyectos.json", {})
    for path in data.get("proyectos", []) if isinstance(data, dict) else []:
        if isinstance(path, str):
            _migrate_tree(Path(path) / ".uxyngraphar" / "sistemas-de-gobernanza", restore_readonly=True)


def _to_4() -> None:
    """Format 4: full uxyn seal (`scripts/comun` -> `scripts/uxyn`, repo governance files)."""
    import specification as spec  # noqa: PLC0415

    _migrate_tree(Path(ar.carpeta_catalogo_autor(str(home_dir()))))
    trash = home_dir() / "papelera"
    if trash.is_dir():
        for entry in sorted(trash.iterdir()):
            if entry.is_dir():
                _migrate_tree(entry)
    data = read_json("proyectos.json", {})
    for path in data.get("proyectos", []) if isinstance(data, dict) else []:
        if isinstance(path, str):
            project = Path(path)
            spec.base.migrar_gobernanza(project)
            _migrate_tree(project / ".uxyngraphar" / "sistemas-de-gobernanza", restore_readonly=True)


# Literal name kept: release tests patch this mapping by source text (1.x contract).
MIGRACIONES = {1: _to_1, 2: _to_2, 3: _to_3, 4: _to_4}
MIGRATIONS = MIGRACIONES


def _compatible_backup(target_format: int) -> str:
    """Return most recent home backup whose format is <= target_format, or empty string."""
    root = home_dir() / "respaldos"
    for folder in sorted(root.glob("casa-*"), reverse=True) if root.is_dir() else []:
        try:
            fmt = json.loads((folder / FORMAT_FILE).read_text(encoding="utf-8")).get("formato", 0)
        except (OSError, ValueError, AttributeError):
            fmt = 0
        if (folder / ".completo").is_file() and isinstance(fmt, int) and fmt <= target_format:
            return str(folder)
    return ""


def _rewrite_launchers_after_home_move(home: Path) -> None:
    """Best-effort: bake the new home path into our launchers after a directory rename."""
    try:
        registro = read_json("instalacion.json", {}) or {}
        ar.crear_lanzadores(str(home), registro if isinstance(registro, dict) else {})
    except (OSError, ValueError, AttributeError, TypeError):
        pass


def migrate() -> tuple[int, str]:
    """Bring home data to FORMATO_CASA (migrating forward or restoring backup on downgrade)."""
    # Ensure kit home lives at ~/.uxyngraphar-local (may rename from ~/.uxyngraphar).
    home = home_dir()
    _rewrite_launchers_after_home_move(home)
    target_fmt = FORMATO_CASA
    current = current_format()
    if current > target_fmt:
        backup = _compatible_backup(target_fmt)
        if not backup:
            return ar.DATOS_INCOMPATIBLES, (
                f"los datos de {home_dir()} tienen formato {current} y esta versi\u00f3n entiende hasta el "
                f"{target_fmt}; no hay respaldo compatible en respaldos/"
            )
        ar.restaurar_casa(str(home_dir()), backup)
        current = current_format()
        if current > target_fmt:
            return ar.DATOS_INCOMPATIBLES, f"el respaldo {backup} no es compatible"
        message = f"datos restaurados desde {backup} (formato {current})"
    else:
        message = f"datos en formato {current}"
    for dest in range(current + 1, target_fmt + 1):
        MIGRATIONS[dest]()
        message = f"datos migrados al formato {dest}"
    settings = read_json(FORMAT_FILE, {})
    write_json(FORMAT_FILE, {**(settings if isinstance(settings, dict) else {}), "formato": target_fmt})
    done, failures = ar.rescatar_catalogo(str(home_dir()))
    if done or failures:
        message += "; " + "; ".join(done + failures)
    return 0, message


ERRNO_ES = {
    errno.ENOENT: "no existe", errno.EACCES: "sin permiso", errno.EPERM: "operaci\u00f3n no permitida",
    errno.EEXIST: "ya existe", errno.ENOTDIR: "no es una carpeta", errno.EISDIR: "es una carpeta, no un archivo",
    errno.ENOSPC: "no queda espacio en el disco", errno.EROFS: "el disco es de solo lectura",
    errno.ENOTEMPTY: "la carpeta no est\u00e1 vac\u00eda", errno.EBUSY: "est\u00e1 en uso",
    errno.ENAMETOOLONG: "el nombre es demasiado largo", errno.ELOOP: "hay un bucle de enlaces simb\u00f3licos",
    errno.EXDEV: "no se puede mover entre discos",
}
JSON_ES = {
    "Expecting value": "se esperaba un valor",
    "Expecting property name enclosed in double quotes": "se esperaba el nombre de una clave entre comillas dobles",
    "Expecting ',' delimiter": "falta una coma",
    "Expecting ':' delimiter": "faltan los dos puntos",
    "Extra data": "sobra texto despu\u00e9s del JSON",
    "Unterminated string starting at": "hay un texto sin cerrar",
    "Invalid control character at": "hay un car\u00e1cter de control no v\u00e1lido",
    "Invalid \\escape": "hay un escape \\ no v\u00e1lido",
    "Illegal trailing comma before end of object": "sobra una coma al final del objeto",
    "Illegal trailing comma before end of array": "sobra una coma al final de la lista",
}


def error_message(exc: BaseException) -> str:
    """Localized user-friendly error message for JSONDecodeError, UnicodeDecodeError, and OSError."""
    import i18n

    if isinstance(exc, json.JSONDecodeError):
        reason = i18n.json_error_message(exc.msg)
        return i18n.t("error.json_invalid_detail", domain="errors", reason=reason, lineno=exc.lineno, colno=exc.colno)
    if isinstance(exc, UnicodeDecodeError):
        return i18n.t("error.utf8_invalid", domain="errors")
    if isinstance(exc, OSError) and exc.errno is not None:
        text = i18n.errno_message(exc.errno) or exc.strerror or str(exc)
        return f"{text}: {exc.filename}" if exc.filename else text
    return str(exc).strip("'\"")


# 1.x compatibility aliases
DISTRIBUCION, ARCHIVO_FORMATO, FORMATO_CASA = DIST_DIR, FORMAT_FILE, HOME_FORMAT
carpeta, leer_json, privada, formato = home_dir, read_json, private_dir, current_format
_a_1, _a_2, _a_3, _a_4 = _to_1, _to_2, _to_3, _to_4
migrar, mensaje_de_error = migrate, error_message


def escribir_json(nombre: str, datos, privado: bool = False) -> Path:
    return write_json(nombre, datos, private=privado)


def _respaldo_compatible() -> str:
    return _compatible_backup(FORMATO_CASA)
