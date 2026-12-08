"""Project-side paths for the motor process core (not governance systems)."""

from __future__ import annotations

import json
from pathlib import Path

PROCESS_DIR = "proceso"
MAP_FILE = "MAPA-DE-VINCULOS.md"
PLANS_INDEX = "PLANES.md"
PLANS_DIR = "planes"
SETTINGS_FILE = "ajustes.uxyn.json"
PLAN_PREFIX = "PLN"

PLAN_STATES = {
    "propuesta": "pendientes",
    "aprobada": "en-progreso",
    "en-curso": "en-progreso",
    "hecha": "completadas",
    "archivada": "archivadas",
    "cancelada": "canceladas",
    "bloqueada": "en-progreso",
}

PROTECTED_REL = (
    f"{PROCESS_DIR}/{MAP_FILE}",
    f"{PROCESS_DIR}/{PLANS_INDEX}",
    f"{PROCESS_DIR}/{SETTINGS_FILE}",
    f"{PROCESS_DIR}/{PLANS_DIR}/**",
)


def root_dir(app_root: Path) -> Path:
    """Return `.uxyngraphar` under the project (creating the name via base when available)."""
    try:
        import specification as spec

        return Path(app_root) / spec.base.CARPETA_RAIZ
    except Exception:
        return Path(app_root) / ".uxyngraphar"


def process_dir(app_root: Path) -> Path:
    return root_dir(app_root) / PROCESS_DIR


def plans_root(app_root: Path) -> Path:
    return process_dir(app_root) / PLANS_DIR


def map_path(app_root: Path) -> Path:
    return process_dir(app_root) / MAP_FILE


def plans_index_path(app_root: Path) -> Path:
    return process_dir(app_root) / PLANS_INDEX


def settings_path(app_root: Path) -> Path:
    return process_dir(app_root) / SETTINGS_FILE


def ensure_layout(app_root: Path) -> Path:
    """Create proceso/ layout and default settings; return proceso dir."""
    base = process_dir(app_root)
    base.mkdir(parents=True, exist_ok=True)
    for folder in sorted(set(PLAN_STATES.values())):
        (plans_root(app_root) / folder).mkdir(parents=True, exist_ok=True)
    settings = settings_path(app_root)
    if not settings.is_file():
        settings.write_text(
            json.dumps(_default_settings(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    index = plans_index_path(app_root)
    if not index.is_file():
        index.write_text("# Planes de implementación\n\n(sin planes)\n", encoding="utf-8")
    return base


def _default_settings() -> dict:
    cfg = _load_acts_config()
    return dict(cfg.get("planner_defaults") or {})


def _load_acts_config() -> dict:
    path = Path(__file__).resolve().parents[3] / "common" / "config" / "process_acts.json"
    return json.loads(path.read_text(encoding="utf-8"))


def load_acts_config() -> dict:
    return _load_acts_config()


def load_settings(app_root: Path) -> dict:
    ensure_layout(app_root)
    path = settings_path(app_root)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        data = {}
    merged = _default_settings()
    if isinstance(data, dict):
        merged.update(data)
    return merged


def state_folder(status: str) -> str:
    if status not in PLAN_STATES:
        raise ValueError(f"Estado de plan desconocido: {status}")
    return PLAN_STATES[status]
