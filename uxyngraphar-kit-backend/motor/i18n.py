"""Runtime i18n engine for uxyngraphar-kit (ISO 639-1 locale packs under locales/)."""

from __future__ import annotations

import argparse
import errno as _errno
import json
import os
from pathlib import Path

MOTOR = Path(__file__).resolve().parent
DEFAULT_LANG = "es"
DOMAINS = ("cli", "panel", "errors", "argparse", "installer")

_ERRNO_NAMES: dict[int, str] = {
    _errno.ENOENT: "ENOENT",
    _errno.EACCES: "EACCES",
    _errno.EPERM: "EPERM",
    _errno.EEXIST: "EEXIST",
    _errno.ENOTDIR: "ENOTDIR",
    _errno.EISDIR: "EISDIR",
    _errno.ENOSPC: "ENOSPC",
    _errno.EROFS: "EROFS",
    _errno.ENOTEMPTY: "ENOTEMPTY",
    _errno.EBUSY: "EBUSY",
    _errno.ENAMETOOLONG: "ENAMETOOLONG",
    _errno.ELOOP: "ELOOP",
    _errno.EXDEV: "EXDEV",
}

_active_lang: str | None = None
_cache: dict[tuple[str, str], dict[str, str]] = {}


def locales_dir() -> Path:
    """Locate locales/ directory in installed zip, post-relocate repo, or spanish/ layout."""
    for candidate in (MOTOR.parent / "locales", MOTOR.parent.parent / "locales"):
        if candidate.is_dir():
            return candidate
    return MOTOR.parent / "locales"


def supported_langs() -> tuple[str, ...]:
    root = locales_dir()
    if not root.is_dir():
        return (DEFAULT_LANG,)
    found = sorted(p.name for p in root.iterdir() if p.is_dir() and len(p.name) == 2 and p.name.isascii())
    return tuple(found) if found else (DEFAULT_LANG,)


def normalize_lang(raw: str | None) -> str:
    if not raw or not isinstance(raw, str):
        return ""
    code = raw.strip().lower().replace("_", "-").split(".", 1)[0].split("-", 1)[0]
    return code if code in supported_langs() else ""


def _saved_home_lang() -> str:
    try:
        # Import the application module (not the flat facade) so static checkers see attributes.
        from modules.device.application import kit_home
        datos = kit_home.leer_json(kit_home.ARCHIVO_FORMATO, {})
        if isinstance(datos, dict):
            return normalize_lang(datos.get("lang") or datos.get("idioma"))
    except Exception:  # noqa: BLE001
        return ""
    return ""


def get_lang() -> str:
    if _active_lang:
        return _active_lang
    env_lang = normalize_lang(os.environ.get("UXYNGRAPHAR_LANG"))
    if env_lang:
        return env_lang
    saved = _saved_home_lang()
    if saved:
        return saved
    return DEFAULT_LANG


def set_lang(lang: str | None) -> str:
    global _active_lang
    if lang is None:
        _active_lang = None
        return get_lang()
    code = normalize_lang(lang)
    if not code:
        raise ValueError(f"unsupported locale: {lang!r} (supported: {', '.join(supported_langs())})")
    _active_lang = code
    return code


def clear_cache() -> None:
    _cache.clear()


def load_domain(lang: str, domain: str) -> dict[str, str]:
    code = normalize_lang(lang) or DEFAULT_LANG
    key = (code, domain)
    if key in _cache:
        return _cache[key]
    path = locales_dir() / code / f"{domain}.json"
    data: dict[str, str] = {}
    if path.is_file():
        raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            data = {str(k): str(v) for k, v in raw.items()}
    _cache[key] = data
    return data


def _format_safe(template: str, params: dict) -> str:
    if not params:
        return template
    try:
        return template.format(**params)
    except (KeyError, ValueError, IndexError):
        if os.environ.get("UXYNGRAPHAR_I18N_STRICT") == "1":
            raise
        return template


def t(key: str, *, domain: str = "cli", lang: str | None = None, **params) -> str:
    active = normalize_lang(lang) if lang else get_lang()
    active = active or DEFAULT_LANG
    table = load_domain(active, domain)
    if key in table:
        return _format_safe(table[key], params)
    if os.environ.get("UXYNGRAPHAR_I18N_STRICT") == "1":
        raise KeyError(f"missing i18n key {domain}.{key!r} for locale {active!r}")
    for fb in (DEFAULT_LANG, "en", "es"):
        if fb == active:
            continue
        fb_table = load_domain(fb, domain)
        if key in fb_table:
            return _format_safe(fb_table[key], params)
    return key


def tn(key_one: str, key_other: str, count: int, *, domain: str = "cli", lang: str | None = None, **params) -> str:
    return t(key_one if count == 1 else key_other, domain=domain, lang=lang, count=count, **params)


def errno_message(err_no: int, lang: str | None = None) -> str | None:
    name = _ERRNO_NAMES.get(err_no)
    if not name:
        return None
    key = f"error.errno.{name}"
    val = t(key, domain="errors", lang=lang)
    return None if val == key else val


def json_error_message(msg: str, lang: str | None = None) -> str:
    key = f"error.json.{msg}"
    val = t(key, domain="errors", lang=lang)
    if val != key:
        return val
    return t("error.json.default", domain="errors", lang=lang)


def panel_bundle(lang: str | None = None) -> dict:
    active = normalize_lang(lang) if lang else get_lang()
    active = active or DEFAULT_LANG
    strings = {**load_domain(active, "errors"), **load_domain(active, "panel")}
    return {
        "lang": active,
        "supported": list(supported_langs()),
        "strings": strings,
    }


def apply_argparse(lang: str | None = None) -> None:
    """Install gettext hooks on argparse for the active locale."""
    active = normalize_lang(lang) if lang else get_lang()
    table = load_domain(active, "argparse")

    def _gettext(text: str) -> str:
        return table.get(text, text)

    def _ngettext(one: str, many: str, n: int) -> str:
        raw = one if n == 1 else many
        return table.get(raw, raw)

    argparse._ = _gettext  # type: ignore[attr-defined]
    argparse.ngettext = _ngettext  # type: ignore[attr-defined]
