"""Project-side paths for the motor process core (not governance systems)."""

from __future__ import annotations

import json
from pathlib import Path

PROCESS_DIR = "proceso"
MAP_FILE = "MAPA-DE-VINCULOS.md"
PLANS_INDEX = "PLANES.md"
PLANS_DIR = "planes"
INSTRUCTIONS_DIR = "instrucciones"
QUESTIONS_DIR = "preguntas"
TOOLS_DIR = "herramientas"
TOOLS_ACTIVE = "vigentes"
TOOLS_PROPOSALS = "propuestas"
AREAS_DIR = "areas"
AREAS_INDEX = "AREAS.md"
SESSION_FILE = "ESTADO.md"
INBOX_FILE = "PENDIENTES.md"
SETTINGS_FILE = "ajustes.uxyn.json"
PLAN_PREFIX = "PLN"
INS_PREFIX = "INS"
PRE_PREFIX = "PRE"
HER_PREFIX = "HER"
PRO_PREFIX = "PRO"
ARE_PREFIX = "ARE"

CARD_STATES = {
    "propuesta": "pendientes",
    "aprobada": "en-progreso",
    "en-curso": "en-progreso",
    "hecha": "completadas",
    "archivada": "archivadas",
    "cancelada": "canceladas",
    "bloqueada": "en-progreso",
    "abierta": "pendientes",
    "resuelta": "completadas",
    "descartada": "canceladas",
    "vigente": "vigentes",
    "retirada": "archivadas",
}

# Alias used by planner
PLAN_STATES = CARD_STATES

PROTECTED_REL = (
    f"{PROCESS_DIR}/{MAP_FILE}",
    f"{PROCESS_DIR}/{PLANS_INDEX}",
    f"{PROCESS_DIR}/{SETTINGS_FILE}",
    f"{PROCESS_DIR}/{SESSION_FILE}",
    f"{PROCESS_DIR}/{INBOX_FILE}",
    f"{PROCESS_DIR}/{AREAS_INDEX}",
    f"{PROCESS_DIR}/{PLANS_DIR}/**",
    f"{PROCESS_DIR}/{INSTRUCTIONS_DIR}/**",
    f"{PROCESS_DIR}/{QUESTIONS_DIR}/**",
    f"{PROCESS_DIR}/{TOOLS_DIR}/**",
    f"{PROCESS_DIR}/{AREAS_DIR}/**",
)


def root_dir(app_root: Path) -> Path:
    try:
        import specification as spec

        return Path(app_root) / spec.base.CARPETA_RAIZ
    except Exception:
        return Path(app_root) / ".uxyngraphar"


def process_dir(app_root: Path) -> Path:
    return root_dir(app_root) / PROCESS_DIR


def plans_root(app_root: Path) -> Path:
    return process_dir(app_root) / PLANS_DIR


def instructions_root(app_root: Path) -> Path:
    return process_dir(app_root) / INSTRUCTIONS_DIR


def questions_root(app_root: Path) -> Path:
    return process_dir(app_root) / QUESTIONS_DIR


def tools_root(app_root: Path) -> Path:
    return process_dir(app_root) / TOOLS_DIR


def areas_root(app_root: Path) -> Path:
    return process_dir(app_root) / AREAS_DIR


def map_path(app_root: Path) -> Path:
    return process_dir(app_root) / MAP_FILE


def plans_index_path(app_root: Path) -> Path:
    return process_dir(app_root) / PLANS_INDEX


def areas_index_path(app_root: Path) -> Path:
    return process_dir(app_root) / AREAS_INDEX


def session_path(app_root: Path) -> Path:
    return process_dir(app_root) / SESSION_FILE


def estado_path(app_root: Path) -> Path:
    return session_path(app_root)


def inbox_path(app_root: Path) -> Path:
    return process_dir(app_root) / INBOX_FILE


def pendientes_path(app_root: Path) -> Path:
    return inbox_path(app_root)


def tools_vigentes(app_root: Path) -> Path:
    return tools_root(app_root) / TOOLS_ACTIVE


def tools_propuestas(app_root: Path) -> Path:
    return tools_root(app_root) / TOOLS_PROPOSALS


def settings_path(app_root: Path) -> Path:
    return process_dir(app_root) / SETTINGS_FILE


def ensure_layout(app_root: Path) -> Path:
    """Create proceso/ layout and default settings; return proceso dir."""
    base = process_dir(app_root)
    base.mkdir(parents=True, exist_ok=True)
    for folder in sorted({v for k, v in CARD_STATES.items() if k not in {"vigente", "retirada"}}):
        (plans_root(app_root) / folder).mkdir(parents=True, exist_ok=True)
        (instructions_root(app_root) / folder).mkdir(parents=True, exist_ok=True)
        (questions_root(app_root) / folder).mkdir(parents=True, exist_ok=True)
    (tools_root(app_root) / TOOLS_ACTIVE).mkdir(parents=True, exist_ok=True)
    (tools_root(app_root) / TOOLS_PROPOSALS).mkdir(parents=True, exist_ok=True)
    (tools_root(app_root) / "archivadas").mkdir(parents=True, exist_ok=True)
    areas_root(app_root).mkdir(parents=True, exist_ok=True)
    settings = settings_path(app_root)
    if not settings.is_file():
        settings.write_text(
            json.dumps(_default_settings(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    for path, title in (
        (plans_index_path(app_root), "# Planes de implementación\n\n(sin planes)\n"),
        (areas_index_path(app_root), "# Áreas del proyecto\n\n(sin áreas)\n"),
        (session_path(app_root), "# Estado de sesión\n\n(sin actividad)\n"),
        (inbox_path(app_root), "# Pendientes humanos\n\n(sin pendientes)\n"),
    ):
        if not path.is_file():
            path.write_text(title, encoding="utf-8")
    return base


def _default_settings() -> dict:
    cfg = _load_acts_config()
    out = dict(cfg.get("planner_defaults") or {})
    out.update(cfg.get("settings_defaults") or {})
    return out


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
    if status not in CARD_STATES:
        raise ValueError(f"Estado desconocido: {status}")
    return CARD_STATES[status]
