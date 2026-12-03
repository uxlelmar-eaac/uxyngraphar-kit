"""Respaldo en GitHub de tus sistemas de gobernanza y tus flujos guardados (Conexiones › GitHub).

Hay un respaldo **general** (todos tus sistemas del catálogo local en `sistemas/<id>/` y tus flujos en `flujos/<id>.json`)
y, si quieres, uno **propio** para cualquier sistema: su repositorio y su token, solo para él (el sistema va en la raíz
de ese repositorio y deja de ir en el general). Quitar el propio vuelve a usar el general.

- El token se guarda en `github.json` de la carpeta de uxyngraphar, privado (0600 en una carpeta 0700), como la sesión del
  kit. Nunca se devuelve: el panel y la CLI solo enseñan sus 4 últimos caracteres.
- Cada respaldo es UN commit por la API de GitHub (sin git instalado). Solo sube lo que cambió; si nada cambió, no hay
  commit. Los archivos que dejaron de existir se borran del repositorio, pero solo los que subió uxyngraphar (los
  apunta en `.uxyngraphar-respaldo.json`); lo demás del repositorio no se toca.
- Nunca sube secretos: se omiten `.env`, llaves y archivos con algo que parece un token o una clave privada.
- Repositorios públicos y privados por igual. GitHub responde 404 cuando el token no ve un repositorio privado: entonces
  se pregunta quién es el token para decir qué falta (marcar el repositorio, «Contents: Read and write», token clásico
  sin «repo», organización o SSO). «Probar conexión» comprueba de verdad que el token escribe, sin dejar nada.
- `url_token()`: la página de GitHub para crear el token con todo puesto salvo el repositorio (GitHub no lo permite).
- Frecuencia: «cambio» (poco después de cada cambio), «diaria», «semanal» o «manual» (solo con «Respaldar ahora»).
  Lo programado se hace mientras el panel está abierto y al usar la CLI (en segundo plano, sin hacerte esperar).
"""
from __future__ import annotations
import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
import casa
ARCHIVO = "github.json"           # configuración (privado: lleva tokens)
ESTADO = "github-estado.json"     # último resultado de cada destino (sin secretos)
CERROJO = "github.lock"
MANIFIESTO = ".uxyngraphar-respaldo.json"
LEEME = "LEEME-UXYNGRAPHAR.md"
GENERAL = "general"
FRECUENCIAS = {"cambio": "Tras cada cambio", "diaria": "Una vez al día", "semanal": "Una vez a la semana",
               "manual": "Solo cuando pulse «Respaldar ahora»"}
ESPERA_CAMBIO = 60            # segundos tras un cambio antes de respaldar (agrupa cambios seguidos)
ESPERA_TRAS_ERROR = 15 * 60
PERIODO = {"diaria": 24 * 3600, "semanal": 7 * 24 * 3600}
URL_REPO = re.compile(r"^(?:https?://)?(?:www\.)?(?:git@)?github\.com[/:]([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$")
IGNORAR_NOMBRES = re.compile(r"^(\.env(\..*)?|.*\.(pem|key|p12|pfx|keystore)|id_(rsa|ed25519|ecdsa|dsa)(\.pub)?|"
                             r"credenciales.*|credentials.*|secrets?\..*|\.npmrc|\.pypirc|sesion\.json)$", re.IGNORECASE)
IGNORAR_CARPETAS = {"__pycache__", ".git", "node_modules", ".venv", "venv"}
SECRETO = re.compile(r"(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|uxk_[A-Za-z0-9_-]{16,}|"
                     r"uxp_[A-Za-z0-9_-]{16,}|sk-(?:ant-|proj-)?[A-Za-z0-9_-]{24,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,}|"
                     r"-----BEGIN [A-Z ]*PRIVATE KEY-----)")
MAX_ARCHIVO = 5 * 1024 * 1024
class ErrorGitHub(ValueError):
    """Un fallo explicable (token, permisos, repositorio): el mensaje es para la persona."""
def _leer() -> dict:
    datos = casa.leer_json(ARCHIVO, {})
    if not isinstance(datos, dict):
        datos = {}
    datos.setdefault(GENERAL, None)
    if not isinstance(datos.get("sistemas"), dict):
        datos["sistemas"] = {}
    return datos
def _guardar(datos: dict) -> None:
    casa.escribir_json(ARCHIVO, datos, privado=True)
def _estado() -> dict:
    datos = casa.leer_json(ESTADO, {})
    return datos if isinstance(datos, dict) else {}
def _guardar_estado(clave: str, valores: dict) -> None:
    datos = _estado()
    datos[clave] = {**(datos.get(clave) or {}), **valores}
    casa.escribir_json(ESTADO, datos)
def _clave(destino: str) -> str:
    return GENERAL if destino == GENERAL else f"sistema:{destino}"
def repo_de_url(url: str) -> tuple[str, str]:
    """(dueño, repositorio) de una URL de GitHub; ValueError con un mensaje claro si no lo es."""
    m = URL_REPO.match(str(url or "").strip())
    if not m:
        raise ValueError("la URL del repositorio debe ser de GitHub, por ejemplo https://github.com/tu-usuario/mis-sistemas")
    return m.group(1), m.group(2)
def _publica(cfg: dict | None) -> dict | None:
    if not cfg:
        return None
    token = str(cfg.get("token") or "")
    return {"repo": cfg.get("repo", ""), "rama": cfg.get("rama", ""), "frecuencia": cfg.get("frecuencia", "manual"),
            "token_guardado": bool(token), "token_final": token[-4:] if len(token) >= 8 else ""}
def _validar_sistema(pid: str) -> str:
    import catalogo
    catalogo.carpeta(pid)   # ValueError/FileNotFoundError si no existe
    return pid
def configuracion() -> dict:
    """Lo que enseñan el panel y la CLI: sin tokens (solo si hay uno y sus 4 últimos caracteres)."""
    datos, estado = _leer(), _estado()
    return {"general": _publica(datos[GENERAL]), "estado_general": estado.get(GENERAL),
            "sistemas": {pid: {**(_publica(cfg) or {}), "estado": estado.get(_clave(pid))}
                         for pid, cfg in sorted(datos["sistemas"].items())},
            "frecuencias": [{"id": k, "nombre": v} for k, v in FRECUENCIAS.items()]}
def guardar(destino: str, repo: str, token: str | None = None, frecuencia: str = "cambio", rama: str = "") -> dict:
    """Guarda el respaldo general (destino «general») o el propio de un sistema (destino = su id).
    Sin `token` se conserva el guardado (para cambiar solo la frecuencia o la URL)."""
    destino = str(destino or GENERAL).strip()
    if destino != GENERAL:
        _validar_sistema(destino)
    dueno, nombre = repo_de_url(repo)
    if frecuencia not in FRECUENCIAS:
        raise ValueError(f"frecuencia «{frecuencia}»: una de {', '.join(FRECUENCIAS)}")
    rama = str(rama or "").strip()
    if rama and not re.fullmatch(r"[A-Za-z0-9._/-]{1,100}", rama):
        raise ValueError("la rama solo puede tener letras, números, «.», «_», «-» y «/»")
    datos = _leer()
    previo = (datos[GENERAL] if destino == GENERAL else datos["sistemas"].get(destino)) or {}
    token = str(token or "").strip() or previo.get("token") or ""
    if not token:
        raise ValueError("falta el token de GitHub (créalo en github.com › Settings › Developer settings, con permiso de escritura en el repositorio)")
    if any(c.isspace() for c in token):
        raise ValueError("el token no puede tener espacios")
    cfg = {"repo": f"https://github.com/{dueno}/{nombre}", "token": token, "frecuencia": frecuencia, "rama": rama}
    if destino == GENERAL:
        datos[GENERAL] = cfg
    else:
        datos["sistemas"][destino] = cfg
    _guardar(datos)
    if previo.get("repo") != cfg["repo"]:   # otro repositorio: el próximo respaldo empieza de cero
        _guardar_estado(_clave(destino), {"huella": None})
    return configuracion()
def quitar(destino: str) -> dict:
    """Quita el respaldo general, o el propio de un sistema (que vuelve a ir en el general)."""
    datos = _leer()
    if destino == GENERAL:
        datos[GENERAL] = None
    else:
        datos["sistemas"].pop(destino, None)
    _guardar(datos)
    estado = _estado()
    estado.pop(_clave(destino), None)
    if destino != GENERAL:
        estado.setdefault(GENERAL, {})["huella"] = None   # el general tiene que volver a incluirlo
    casa.escribir_json(ESTADO, estado)
    return configuracion()
def _cfg(destino: str) -> dict:
    datos = _leer()
    cfg = datos[GENERAL] if destino == GENERAL else datos["sistemas"].get(destino)
    if not cfg:
        raise ValueError("no hay respaldo configurado" + ("" if destino == GENERAL else f" propio para «{destino}»"))
    return cfg
def _api_base() -> str:
    return (os.environ.get("UXYNGRAPHAR_GITHUB_API") or "https://api.github.com").rstrip("/")
PAGINA_NUEVO_PAT = "https://github.com/settings/personal-access-tokens/new"
def url_token(repo: str | None = None, destino: str = GENERAL) -> str:
    """Página de GitHub para crear el token, con el nombre, la descripción, la caducidad y el permiso
    «Contents: Read and write» ya puestos (y el dueño, si se sabe el repositorio). GitHub no deja marcar el repositorio
    desde la URL: eso lo elige la persona en «Repository access › Only select repositories»."""
    dueno = nombre = ""
    try:
        dueno, nombre = repo_de_url(repo or "")
    except ValueError:
        pass
    hoy = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    base = f"uxyngraphar {nombre or ('respaldo' if destino == GENERAL else destino)}"
    parametros = {
        "name": f"{base[:40 - len(hoy) - 1]} {hoy}",
        "description": (f"Respaldo de uxyngraphar en {dueno}/{nombre}. " if nombre else "Respaldo de uxyngraphar. ")
        + "Dale acceso solo a ese repositorio (Only select repositories).",
        "expires_in": "366",
        "contents": "write",
        "metadata": "read",
    }
    if dueno:
        parametros["target_name"] = dueno
    return f"{PAGINA_NUEVO_PAT}?{urllib.parse.urlencode(parametros, quote_via=urllib.parse.quote)}"
PASOS_NUEVO_PAT = ("1. Pulsa «Crear token en GitHub»: se abre con el nombre, la caducidad y el permiso «Contents: Read and write» "
               "ya puestos.",
               "2. En «Repository access» elige «Only select repositories» y marca solo el repositorio del respaldo "
               "(GitHub no deja dejarlo marcado desde aquí).",
               "3. Pulsa «Generate token», cópialo y pégalo aquí.")
AVISO_UN_REPOSITORIO = ("Recomendado: da acceso al token SOLO al repositorio donde se guardarán tus sistemas de uxyngraphar, no a todos "
               "tus repositorios. Si el token se filtrara, no expondría nada más.")
class _Cliente:
    def __init__(self, token: str, dueno: str, nombre: str):
        if os.environ.get("UXYNGRAPHAR_SIN_RED") and not os.environ.get("UXYNGRAPHAR_GITHUB_API"):
            raise ErrorGitHub("sin red (UXYNGRAPHAR_SIN_RED)")
        self.token, self.dueno, self.nombre = token, dueno, nombre
        self.ruta = f"/repos/{urllib.parse.quote(dueno)}/{urllib.parse.quote(nombre)}"
        self.cabeceras: dict[str, str] = {}   # las de la última respuesta (en minúsculas)

    def pedir(self, metodo: str, ruta: str, cuerpo: dict | None = None, permitir: tuple[int, ...] = ()) -> tuple[int, dict]:
        datos = None if cuerpo is None else json.dumps(cuerpo).encode()
        cabeceras = {"Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
                     "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "uxyngraphar-kit",
                     **({"Content-Type": "application/json"} if datos is not None else {})}
        url = _api_base() + ruta   # https://api.github.com (o la de pruebas)
        pedido = urllib.request.Request(url, data=datos, method=metodo, headers=cabeceras)  # noqa: S310
        try:
            with urllib.request.urlopen(pedido, timeout=60) as r:  # noqa: S310 - API de GitHub (o la de pruebas)
                self.cabeceras = {k.lower(): v for k, v in r.headers.items()}
                texto = r.read().decode() or "{}"
                return r.status, json.loads(texto)
        except urllib.error.HTTPError as e:
            try:
                self.cabeceras = {k.lower(): v for k, v in (e.headers or {}).items()}
                texto = e.read().decode(errors="replace")
            finally:
                e.close()   # sin esto, Python 3.14 avisa (ResourceWarning) al recoger el error
            try:
                cuerpo_error = json.loads(texto or "{}")
            except ValueError:
                cuerpo_error = {"message": texto[:200]}
            if not isinstance(cuerpo_error, dict):
                cuerpo_error = {}
            if e.code in permitir:
                return e.code, cuerpo_error
            raise ErrorGitHub(_explicar(e.code, cuerpo_error, self)) from None
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise ErrorGitHub(f"no se pudo conectar con GitHub: {getattr(e, 'reason', e)}") from None
def _repo(c: _Cliente | None) -> str:
    return f"{c.dueno}/{c.nombre}" if c else "el repositorio"
def _sin_escritura(c: _Cliente | None) -> str:
    return (f"el token puede leer {_repo(c)} pero no escribir en él: en GitHub edita el token y en «Permissions › Repository "
            "permissions» pon «Contents: Read and write»")
def _explicar(codigo: int, cuerpo, c: _Cliente | None = None) -> str:
    detalle = str((cuerpo or {}).get("message") or "") if isinstance(cuerpo, dict) else ""
    cab = c.cabeceras if c else {}
    if codigo == 401:
        return "GitHub rechazó el token: revisa que esté bien copiado y no haya caducado (si caducó, crea otro)"
    if codigo in (403, 429) and ("rate limit" in detalle.lower() or cab.get("x-ratelimit-remaining") == "0"):
        return "GitHub limitó las peticiones por un rato; vuelve a intentarlo en unos minutos"
    if codigo == 403 and cab.get("x-github-sso"):
        return ("tu organización exige autorizar el token con SSO: en GitHub › Settings › Personal access tokens, pulsa "
                "«Configure SSO» › «Authorize» junto a la organización")
    if codigo == 403:
        return _sin_escritura(c)
    if codigo == 404:
        return (f"GitHub no deja al token ver {_repo(c)}: revisa la URL y que el token tenga acceso a ese repositorio "
                "(en un repositorio privado, «Repository access › Only select repositories» y márcalo)")
    if codigo == 409:
        return "GitHub dice que el repositorio cambió mientras se respaldaba; vuelve a intentarlo"
    if codigo == 422:
        return f"GitHub no aceptó el cambio: {detalle or 'datos no válidos'}"
    return f"GitHub respondió {codigo}" + (f": {detalle}" if detalle else "")

from .respaldo_github_sin import _sin_acceso, _info_repo, _puede_escribir, probar, _archivos_de, _contenido, huella, _sha_git, _leeme, _ahora, respaldar, _subir, _vacio, _primer_commit, _manifiesto_previo, _segundos  # noqa: E402
from .respaldo_github_pendientes import pendientes, _cerrojo, si_toca, lanzar_en_fondo, vigilar  # noqa: E402

