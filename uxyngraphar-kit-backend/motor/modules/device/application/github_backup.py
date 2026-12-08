"""GitHub API backup configuration, PAT helper URLs, and authenticated HTTP client."""
from __future__ import annotations

import json
import os
import re
import subprocess  # noqa: F401 - kept for 1.x test monkeypatch compatibility
import time  # noqa: F401 - kept for 1.x test monkeypatch compatibility
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

import kit_home as home_mod

CONFIG_FILE = "github.json"
STATE_FILE = "github-estado.json"
LOCK_FILE = "github.lock"
MANIFEST_FILE = ".uxyngraphar-respaldo.json"
README_FILE = "LEEME-UXYNGRAPHAR.md"
GENERAL = "general"
FREQUENCIES = {
    "cambio": "Tras cada cambio",
    "diaria": "Una vez al d\u00eda",
    "semanal": "Una vez a la semana",
    "manual": "Solo cuando pulse \u00abRespaldar ahora\u00bb",
}
CHANGE_DELAY = 60
ERROR_COOLDOWN = 15 * 60
PERIODS = {"diaria": 24 * 3600, "semanal": 7 * 24 * 3600}
REPO_URL_RE = re.compile(r"^(?:https?://)?(?:www\.)?(?:git@)?github\.com[/:]([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$")
IGNORE_NAMES_RE = re.compile(
    r"^(\.env(\..*)?|.*\.(pem|key|p12|pfx|keystore)|id_(rsa|ed25519|ecdsa|dsa)(\.pub)?|"
    r"credenciales.*|credentials.*|secrets?\..*|\.npmrc|\.pypirc|sesion\.json)$",
    re.IGNORECASE,
)
IGNORE_DIRS = {"__pycache__", ".git", "node_modules", ".venv", "venv"}
SECRET_RE = re.compile(
    r"(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|uxk_[A-Za-z0-9_-]{16,}|"
    r"uxp_[A-Za-z0-9_-]{16,}|sk-(?:ant-|proj-)?[A-Za-z0-9_-]{24,}|AKIA[0-9A-Z]{16}|"
    r"xox[baprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
)
MAX_FILE_BYTES = 5 * 1024 * 1024
NEW_PAT_URL = "https://github.com/settings/personal-access-tokens/new"
NEW_PAT_STEPS = (
    "1. Pulsa \u00abCrear token en GitHub\u00bb: se abre con el nombre, la caducidad y el permiso \u00abContents: Read and write\u00bb ya puestos.",
    "2. En \u00abRepository access\u00bb elige \u00abOnly select repositories\u00bb y marca solo el repositorio del respaldo (GitHub no deja dejarlo marcado desde aqu\u00ed).",
    "3. Pulsa \u00abGenerate token\u00bb, c\u00f3pialo y p\u00e9galo aqu\u00ed.",
)
SINGLE_REPO_NOTE = (
    "Recomendado: da acceso al token SOLO al repositorio donde se guardar\u00e1n tus sistemas de uxyngraphar, no a todos "
    "tus repositorios. Si el token se filtrara, no expondr\u00eda nada m\u00e1s."
)


class GitHubError(ValueError):
    """User-explainable GitHub API failure (token, permissions, or repository access)."""


def _read_config() -> dict:
    data = home_mod.leer_json(CONFIG_FILE, {})
    if not isinstance(data, dict):
        data = {}
    data.setdefault(GENERAL, None)
    if not isinstance(data.get("sistemas"), dict):
        data["sistemas"] = {}
    return data


def _write_config(data: dict) -> None:
    home_mod.escribir_json(CONFIG_FILE, data, privado=True)


def _read_state() -> dict:
    data = home_mod.leer_json(STATE_FILE, {})
    return data if isinstance(data, dict) else {}


def _save_state(key: str, values: dict) -> None:
    data = _read_state()
    data[key] = {**(data.get(key) or {}), **values}
    home_mod.escribir_json(STATE_FILE, data)


def _target_key(target: str) -> str:
    return GENERAL if target == GENERAL else f"sistema:{target}"


def repo_from_url(url: str) -> tuple[str, str]:
    """Extract (owner, repo) from a GitHub URL or raise ValueError."""
    match = REPO_URL_RE.match(str(url or "").strip())
    if not match:
        raise ValueError("la URL del repositorio debe ser de GitHub, por ejemplo https://github.com/tu-usuario/mis-sistemas")
    return match.group(1), match.group(2)


def _public_config(cfg: dict | None) -> dict | None:
    if not cfg:
        return None
    tok = str(cfg.get("token") or "")
    return {
        "repo": cfg.get("repo", ""), "rama": cfg.get("rama", ""),
        "frecuencia": cfg.get("frecuencia", "manual"),
        "token_guardado": bool(tok), "token_final": tok[-4:] if len(tok) >= 8 else "",
    }


def _validate_system(system_id: str) -> str:
    import catalog

    catalogo.carpeta(system_id)
    return system_id


def get_config() -> dict:
    """Return redacted backup configuration safe for panel and CLI display."""
    data, state = _read_config(), _read_state()
    return {
        "general": _public_config(data[GENERAL]),
        "estado_general": state.get(GENERAL),
        "sistemas": {
            sid: {**(_public_config(cfg) or {}), "estado": state.get(_target_key(sid))}
            for sid, cfg in sorted(data["sistemas"].items())
        },
        "frecuencias": [{"id": k, "nombre": v} for k, v in FREQUENCIES.items()],
    }


def save_config(target: str, repo_url: str, token: str | None = None, frequency: str = "cambio", branch: str = "") -> dict:
    """Save general or per-system GitHub backup configuration, preserving token if omitted."""
    target = str(target or GENERAL).strip()
    if target != GENERAL:
        _validate_system(target)
    owner, name = repo_from_url(repo_url)
    if frequency not in FREQUENCIES:
        raise ValueError(f"frecuencia \u00ab{frequency}\u00bb: una de {', '.join(FREQUENCIES)}")
    branch = str(branch or "").strip()
    if branch and not re.fullmatch(r"[A-Za-z0-9._/-]{1,100}", branch):
        raise ValueError("la rama solo puede tener letras, n\u00fameros, \u00ab.\u00bb, \u00ab_\u00bb, \u00ab-\u00bb y \u00ab/\u00bb")
    data = _read_config()
    prev = (data[GENERAL] if target == GENERAL else data["sistemas"].get(target)) or {}
    token_str = str(token or "").strip() or prev.get("token") or ""
    if not token_str:
        raise ValueError("falta el token de GitHub (cr\u00e9alo en github.com \u203a Settings \u203a Developer settings, con permiso de escritura en el repositorio)")
    if any(ch.isspace() for ch in token_str):
        raise ValueError("el token no puede tener espacios")
    cfg = {"repo": f"https://github.com/{owner}/{name}", "token": token_str, "frecuencia": frequency, "rama": branch}
    if target == GENERAL:
        data[GENERAL] = cfg
    else:
        data["sistemas"][target] = cfg
    _write_config(data)
    if prev.get("repo") != cfg["repo"]:
        _save_state(_target_key(target), {"huella": None})
    return get_config()


def remove_config(target: str) -> dict:
    """Remove general or per-system GitHub backup config."""
    data = _read_config()
    if target == GENERAL:
        data[GENERAL] = None
    else:
        data["sistemas"].pop(target, None)
    _write_config(data)
    state = _read_state()
    state.pop(_target_key(target), None)
    if target != GENERAL:
        state.setdefault(GENERAL, {})["huella"] = None
    home_mod.escribir_json(STATE_FILE, state)
    return get_config()


def _require_config(target: str) -> dict:
    data = _read_config()
    cfg = data[GENERAL] if target == GENERAL else data["sistemas"].get(target)
    if not cfg:
        raise ValueError("no hay respaldo configurado" + ("" if target == GENERAL else f" propio para \u00ab{target}\u00bb"))
    return cfg


def _api_base() -> str:
    return (os.environ.get("UXYNGRAPHAR_GITHUB_API") or "https://api.github.com").rstrip("/")


def token_url(repo_url: str | None = None, target: str = GENERAL) -> str:
    """Return GitHub fine-grained PAT creation URL prefilled with name, expiry, and permissions."""
    owner = name = ""
    try:
        owner, name = repo_from_url(repo_url or "")
    except ValueError:
        pass
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    base_name = f"uxyngraphar {name or ('respaldo' if target == GENERAL else target)}"
    params = {
        "name": f"{base_name[:40 - len(today) - 1]} {today}",
        "description": (f"Respaldo de uxyngraphar en {owner}/{name}. " if name else "Respaldo de uxyngraphar. ")
        + "Dale acceso solo a ese repositorio (Only select repositories).",
        "expires_in": "366", "contents": "write", "metadata": "read",
    }
    if owner:
        params["target_name"] = owner
    return f"{NEW_PAT_URL}?{urllib.parse.urlencode(params, quote_via=urllib.parse.quote)}"


class _GitHubClient:
    def __init__(self, token: str, owner: str, name: str):
        if os.environ.get("UXYNGRAPHAR_SIN_RED") and not os.environ.get("UXYNGRAPHAR_GITHUB_API"):
            raise GitHubError("sin red (UXYNGRAPHAR_SIN_RED)")
        self.token, self.dueno, self.nombre = token, owner, name
        self.ruta = f"/repos/{urllib.parse.quote(owner)}/{urllib.parse.quote(name)}"
        self.cabeceras: dict[str, str] = {}

    def request(self, method: str, path: str, body: dict | None = None, allow: tuple[int, ...] = ()) -> tuple[int, dict]:
        raw = None if body is None else json.dumps(body).encode()
        headers = {
            "Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "uxyngraphar-kit",
            **({"Content-Type": "application/json"} if raw is not None else {}),
        }
        req = urllib.request.Request(_api_base() + path, data=raw, method=method, headers=headers)  # noqa: S310
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
                self.cabeceras = {k.lower(): v for k, v in resp.headers.items()}
                return resp.status, json.loads(resp.read().decode() or "{}")
        except urllib.error.HTTPError as exc:
            try:
                self.cabeceras = {k.lower(): v for k, v in (exc.headers or {}).items()}
                text = exc.read().decode(errors="replace")
            finally:
                exc.close()
            try:
                err_body = json.loads(text or "{}")
            except ValueError:
                err_body = {"message": text[:200]}
            if not isinstance(err_body, dict):
                err_body = {}
            if exc.code in allow:
                return exc.code, err_body
            raise GitHubError(_explain_error(exc.code, err_body, self)) from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise GitHubError(f"no se pudo conectar con GitHub: {getattr(exc, 'reason', exc)}") from None

    def pedir(self, metodo: str, ruta: str, cuerpo: dict | None = None, permitir: tuple[int, ...] = ()) -> tuple[int, dict]:
        return self.request(metodo, ruta, cuerpo, permitir)


def _repo_label(client: _GitHubClient | None) -> str:
    return f"{client.dueno}/{client.nombre}" if client else "el repositorio"


def _no_write_msg(client: _GitHubClient | None) -> str:
    return (
        f"el token puede leer {_repo_label(client)} pero no escribir en \u00e9l: en GitHub edita el token y en "
        "\u00abPermissions \u203a Repository permissions\u00bb pon \u00abContents: Read and write\u00bb"
    )


def _explain_error(code: int, body, client: _GitHubClient | None = None) -> str:
    detail = str((body or {}).get("message") or "") if isinstance(body, dict) else ""
    hdrs = client.cabeceras if client else {}
    if code == 401:
        return "GitHub rechaz\u00f3 el token: revisa que est\u00e9 bien copiado y no haya caducado (si caduc\u00f3, crea otro)"
    if code in (403, 429) and ("rate limit" in detail.lower() or hdrs.get("x-ratelimit-remaining") == "0"):
        return "GitHub limit\u00f3 las peticiones por un rato; vuelve a intentarlo en unos minutos"
    if code == 403 and hdrs.get("x-github-sso"):
        return ("tu organizaci\u00f3n exige autorizar el token con SSO: en GitHub \u203a Settings \u203a Personal access tokens, "
                "pulsa \u00abConfigure SSO\u00bb \u203a \u00abAuthorize\u00bb junto a la organizaci\u00f3n")
    if code == 403:
        return _no_write_msg(client)
    if code == 404:
        return (f"GitHub no deja al token ver {_repo_label(client)}: revisa la URL y que el token tenga acceso a ese repositorio "
                "(en un repositorio privado, \u00abRepository access \u203a Only select repositories\u00bb y m\u00e1rcalo)")
    if code == 409:
        return "GitHub dice que el repositorio cambi\u00f3 mientras se respaldaba; vuelve a intentarlo"
    if code == 422:
        reason = detail or "datos no v\u00e1lidos"
        return f"GitHub no acept\u00f3 el cambio: {reason}"
    return f"GitHub respondi\u00f3 {code}" + (f": {detail}" if detail else "")


# 1.x compatibility aliases (defined before submodule imports)
casa = home_mod
ARCHIVO, ESTADO, CERROJO, MANIFIESTO, LEEME = CONFIG_FILE, STATE_FILE, LOCK_FILE, MANIFEST_FILE, README_FILE
FRECUENCIAS, ESPERA_CAMBIO, ESPERA_TRAS_ERROR, PERIODO = FREQUENCIES, CHANGE_DELAY, ERROR_COOLDOWN, PERIODS
URL_REPO, IGNORAR_NOMBRES, IGNORAR_CARPETAS, SECRETO, MAX_ARCHIVO = REPO_URL_RE, IGNORE_NAMES_RE, IGNORE_DIRS, SECRET_RE, MAX_FILE_BYTES
PAGINA_NUEVO_PAT, PASOS_NUEVO_PAT, AVISO_UN_REPOSITORIO = NEW_PAT_URL, NEW_PAT_STEPS, SINGLE_REPO_NOTE
ErrorGitHub, _Cliente = GitHubError, _GitHubClient
_leer, _guardar, _estado, _guardar_estado, _clave = _read_config, _write_config, _read_state, _save_state, _target_key
repo_de_url, _publica, _validar_sistema, configuracion = repo_from_url, _public_config, _validate_system, get_config
quitar, _cfg, url_token = remove_config, _require_config, token_url
_repo, _sin_escritura, _explicar = _repo_label, _no_write_msg, _explain_error


def guardar(destino: str, repo: str, token: str | None = None, frecuencia: str = "cambio", rama: str = "") -> dict:
    return save_config(destino, repo, token, frecuencia, rama)


from .github_backup_pending import (  # noqa: E402, F401
    _cerrojo, launch_in_background, lanzar_en_fondo, pendientes, pending_targets, run_if_due, si_toca, vigilar, watch,
)
from .github_backup_sync import (  # noqa: E402, F401
    _ahora, _archivos_de, _contenido, _info_repo, _leeme, _manifiesto_previo, _primer_commit, _puede_escribir,
    _segundos, _sha_git, _sin_acceso, _subir, _vacio, huella, probar, respaldar,
)

import catalog  # noqa: E402
catalogo = catalog
