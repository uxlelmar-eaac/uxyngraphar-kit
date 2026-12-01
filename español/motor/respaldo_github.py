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


# ── configuración ─────────────────────────────────────────────────────────────────────────────────────────────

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


# ── API de GitHub ─────────────────────────────────────────────────────────────────────────────────────────────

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


def _sin_acceso(c: _Cliente, codigo: int) -> ErrorGitHub:
    """El repositorio dio 403/404: ¿token sin acceso (lo normal en uno privado), URL mal, token clásico sin «repo» o SSO?
    GitHub responde 404 a propósito cuando el token no ve un repositorio privado, así que se pregunta quién es el token."""
    if codigo == 403 and c.cabeceras.get("x-github-sso"):
        return ErrorGitHub(_explicar(403, {}, c))
    cu, yo = c.pedir("GET", "/user", permitir=(401, 403, 404))
    if cu == 401:
        return ErrorGitHub(_explicar(401, {}, c))
    cuenta = str(yo.get("login") or "") if cu == 200 else ""
    alcances = c.cabeceras.get("x-oauth-scopes")
    if c.token.startswith("ghp_") or (alcances is not None and not c.token.startswith("github_pat_")):
        lista = {a.strip() for a in (alcances or "").split(",") if a.strip()}
        if "repo" not in lista:
            return ErrorGitHub(f"es un token clásico sin el permiso «repo», así que no puede ver repositorios privados "
                               f"como {_repo(c)}: crea uno nuevo con «Crear token en GitHub»")
    pista = (f" Si {c.dueno} es una organización, el token tiene que crearse con «Resource owner» = {c.dueno} (y quizá lo "
             "tenga que aprobar)." if cuenta and cuenta.lower() != c.dueno.lower() else "")
    return ErrorGitHub(f"el token{f' (de {cuenta})' if cuenta else ''} no ve {_repo(c)}: si es privado, en GitHub edita el "
                       f"token y en «Repository access» elige «Only select repositories» y marca {_repo(c)}; si no, revisa "
                       f"la URL.{pista}")


def _info_repo(c: _Cliente) -> dict:
    codigo, info = c.pedir("GET", c.ruta, permitir=(403, 404))
    if codigo in (403, 404):
        raise _sin_acceso(c, codigo)
    return info


def _puede_escribir(c: _Cliente) -> tuple[bool | None, bool]:
    """(¿puede escribir?, ¿repositorio vacío?) sin cambiar nada visible: crea un blob suelto (git lo descarta solo, no
    queda en ninguna rama ni commit). En un repositorio vacío GitHub no admite blobs: se pide crear un archivo sin
    contenido, que GitHub rechaza (422) si el token puede escribir o con 403/404 si no, y no se escribe nada."""
    codigo, _ = c.pedir("POST", f"{c.ruta}/git/blobs", {"content": "uxyngraphar: prueba de escritura", "encoding": "utf-8"},
                        permitir=(403, 404, 409, 422))
    if codigo in (200, 201):
        return True, False
    if codigo in (403, 404):
        return False, False
    if codigo != 409:
        return None, False
    codigo, _ = c.pedir("PUT", f"{c.ruta}/contents/{LEEME}", {"message": "uxyngraphar: prueba de escritura"},
                        permitir=(400, 403, 404, 409, 422))
    return (True if codigo == 422 else False if codigo in (403, 404) else None), True


def probar(destino: str = GENERAL, repo: str | None = None, token: str | None = None) -> dict:
    """Comprueba la URL y que el token puede leer Y escribir en el repositorio (público o privado) sin dejar nada en él."""
    previo = {}
    try:
        previo = _cfg(destino)
    except ValueError:
        pass
    dueno, nombre = repo_de_url(repo or previo.get("repo") or "")
    token = str(token or "").strip() or previo.get("token")
    if not token:
        raise ValueError("falta el token de GitHub")
    cliente = _Cliente(token, dueno, nombre)
    info = _info_repo(cliente)
    escribe, vacio = _puede_escribir(cliente)
    if escribe is False:
        raise ErrorGitHub(_sin_escritura(cliente))
    privado = bool(info.get("private"))
    avisos = []
    if not privado:
        avisos.append("El repositorio es público: cualquiera podrá ver tus sistemas.")
    if vacio:
        avisos.append("Está vacío: el primer respaldo creará LEEME-UXYNGRAPHAR.md.")
    if escribe is None:
        avisos.append("No se pudo confirmar el permiso de escritura; se sabrá en el primer respaldo.")
    return {"ok": True, "repo": info.get("full_name") or f"{dueno}/{nombre}", "privado": privado,
            "rama": info.get("default_branch") or "main", "vacio": vacio, "escritura": escribe is True,
            "aviso": " ".join(avisos)}


# ── qué se respalda ───────────────────────────────────────────────────────────────────────────────────────────

def _archivos_de(carpeta: Path, prefijo: str, omitidos: list[str]) -> dict[str, Path]:
    salida: dict[str, Path] = {}
    for ruta in sorted(carpeta.rglob("*")):
        rel = ruta.relative_to(carpeta)
        if any(p in IGNORAR_CARPETAS for p in rel.parts) or not ruta.is_file() or ruta.is_symlink():
            continue
        destino = f"{prefijo}{rel.as_posix()}"
        if IGNORAR_NOMBRES.match(ruta.name) or ruta.suffix in (".pyc", ".pyo"):
            omitidos.append(destino)
            continue
        salida[destino] = ruta
    return salida


def _contenido(destino: str) -> tuple[dict[str, Path], list[str]]:
    """{ruta en el repositorio: archivo local} y los omitidos por nombre."""
    import catalogo
    import flujos_guardados
    omitidos: list[str] = []
    if destino != GENERAL:
        return _archivos_de(catalogo.carpeta(destino), "", omitidos), omitidos
    propios = set(_leer()["sistemas"])
    archivos: dict[str, Path] = {}
    for pid, (carpeta, _) in catalogo._sistemas(None).items():
        if pid not in propios:
            archivos.update(_archivos_de(carpeta, f"sistemas/{pid}/", omitidos))
    carpeta_flujos = flujos_guardados._carpeta()
    for ruta in sorted(carpeta_flujos.glob("*.json")) if carpeta_flujos.is_dir() else []:
        archivos[f"flujos/{ruta.name}"] = ruta
    return archivos, omitidos


def huella(destino: str) -> str:
    """Cambia cuando cambia algo de lo que se respalda (rutas, tamaños y fechas): decide «tras cada cambio»."""
    archivos, _ = _contenido(destino)
    h = hashlib.sha256()
    for rel, ruta in sorted(archivos.items()):
        try:
            st = ruta.stat()
        except OSError:
            continue
        h.update(f"{rel}\0{st.st_size}\0{st.st_mtime_ns}\n".encode())
    return h.hexdigest()


def _sha_git(datos: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(datos) + datos, usedforsecurity=False).hexdigest()


def _leeme(destino: str) -> bytes:
    if destino == GENERAL:
        texto = ("# Respaldo de uxyngraphar\n\nCopia automática de tus sistemas de gobernanza (`sistemas/`) y tus flujos "
                 "guardados (`flujos/`), hecha por el kit de uxyngraphar.\n\nPara recuperar un sistema, copia su carpeta en "
                 "tu catálogo local o impórtalo desde el panel («Mis sistemas › Importar»).\n")
    else:
        texto = (f"# Respaldo de uxyngraphar: {destino}\n\nCopia automática del sistema de gobernanza «{destino}», hecha por "
                 "el kit de uxyngraphar. Para recuperarlo, impórtalo desde el panel («Mis sistemas › Importar»).\n")
    return texto.encode()


# ── respaldar ─────────────────────────────────────────────────────────────────────────────────────────────────

def _ahora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def respaldar(destino: str = GENERAL, motivo: str = "manual") -> dict:
    """Un commit con lo que cambió desde el último respaldo. Guarda el resultado (bien o mal) para enseñarlo."""
    clave = _clave(destino)
    hora = _ahora()
    try:
        cfg = _cfg(destino)
        huella_actual = huella(destino)
        r = _subir(destino, cfg, motivo)
    except (ErrorGitHub, ValueError, FileNotFoundError, OSError) as e:
        _guardar_estado(clave, {"intento": hora, "resultado": "error", "error": casa.mensaje_de_error(e)})
        raise
    _guardar_estado(clave, {"intento": hora, "ultimo_ok": hora, "resultado": "sin_cambios" if not r["commit"] else "ok",
                            "error": "", "huella": huella_actual, "commit": r["commit"] or (_estado().get(clave) or {}).get("commit"),
                            "url": r["url"] or (_estado().get(clave) or {}).get("url"), "archivos": r["archivos"],
                            "omitidos": r["omitidos"]})
    return r


def _subir(destino: str, cfg: dict, motivo: str) -> dict:
    dueno, nombre = repo_de_url(cfg["repo"])
    c = _Cliente(cfg["token"], dueno, nombre)
    archivos, omitidos = _contenido(destino)
    nuevos: dict[str, bytes] = {}
    for rel, ruta in archivos.items():
        datos = ruta.read_bytes()
        if len(datos) > MAX_ARCHIVO:
            omitidos.append(rel)
            continue
        if SECRETO.search(datos.decode("utf-8", errors="ignore")):
            omitidos.append(rel)
            continue
        nuevos[rel] = datos
    nuevos[LEEME] = _leeme(destino)
    manifiesto = sorted(nuevos)
    nuevos[MANIFIESTO] = (json.dumps({"formato": 1, "origen": "uxyngraphar", "destino": destino, "archivos": manifiesto},
                                     ensure_ascii=False, indent=2) + "\n").encode()

    info = _info_repo(c)
    rama_defecto = info.get("default_branch") or "main"
    rama = cfg.get("rama") or rama_defecto
    codigo, ref = c.pedir("GET", f"{c.ruta}/git/ref/heads/{urllib.parse.quote(rama)}", permitir=(404, 409))
    if codigo == 409 or (codigo == 404 and rama == rama_defecto and _vacio(c, rama_defecto)):
        _primer_commit(c, rama, destino)   # repositorio vacío: la API de git necesita un primer commit
        codigo, ref = c.pedir("GET", f"{c.ruta}/git/ref/heads/{urllib.parse.quote(rama)}")
    rama_nueva = codigo == 404
    if rama_nueva:
        _, ref = c.pedir("GET", f"{c.ruta}/git/ref/heads/{urllib.parse.quote(rama_defecto)}")
    base = ref["object"]["sha"]
    _, commit_base = c.pedir("GET", f"{c.ruta}/git/commits/{base}")
    arbol_base = commit_base["tree"]["sha"]
    _, arbol = c.pedir("GET", f"{c.ruta}/git/trees/{arbol_base}?recursive=1")
    existentes = {e["path"]: e["sha"] for e in arbol.get("tree", []) if e.get("type") == "blob"}
    previos = _manifiesto_previo(c, existentes.get(MANIFIESTO))

    entradas: list[dict] = []
    for rel, datos in sorted(nuevos.items()):
        if existentes.get(rel) == _sha_git(datos):
            continue
        _, blob = c.pedir("POST", f"{c.ruta}/git/blobs", {"content": base64.b64encode(datos).decode(), "encoding": "base64"})
        entradas.append({"path": rel, "mode": "100644", "type": "blob", "sha": blob["sha"]})
    borrados = [rel for rel in previos if rel not in nuevos and rel in existentes]
    entradas += [{"path": rel, "mode": "100644", "type": "blob", "sha": None} for rel in borrados]
    resultado = {"commit": None, "url": None, "archivos": len(manifiesto), "cambiados": 0, "borrados": 0,
                 "omitidos": sorted(set(omitidos)), "repo": f"{dueno}/{nombre}", "rama": rama}
    if not entradas and not rama_nueva:
        return resultado
    _, nuevo_arbol = c.pedir("POST", f"{c.ruta}/git/trees", {"base_tree": arbol_base, "tree": entradas})
    mensaje = (f"uxyngraphar: respaldo {'general' if destino == GENERAL else 'de ' + destino} ({motivo}) · "
               f"{len(entradas) - len(borrados)} cambiado(s), {len(borrados)} borrado(s)")
    _, commit = c.pedir("POST", f"{c.ruta}/git/commits", {"message": mensaje, "tree": nuevo_arbol["sha"], "parents": [base]})
    if rama_nueva:
        c.pedir("POST", f"{c.ruta}/git/refs", {"ref": f"refs/heads/{rama}", "sha": commit["sha"]})
    else:
        c.pedir("PATCH", f"{c.ruta}/git/refs/heads/{urllib.parse.quote(rama)}", {"sha": commit["sha"], "force": False})
    return {**resultado, "commit": commit["sha"], "url": f"https://github.com/{dueno}/{nombre}/commit/{commit['sha']}",
            "cambiados": len(entradas) - len(borrados), "borrados": len(borrados)}


def _vacio(c: _Cliente, rama: str) -> bool:
    codigo, _ = c.pedir("GET", f"{c.ruta}/commits?per_page=1", permitir=(409, 404))
    return codigo == 409


def _primer_commit(c: _Cliente, rama: str, destino: str) -> None:
    c.pedir("PUT", f"{c.ruta}/contents/{LEEME}", {"message": "uxyngraphar: inicia el respaldo", "branch": rama,
                                                 "content": base64.b64encode(_leeme(destino)).decode()})


def _manifiesto_previo(c: _Cliente, sha: str | None) -> list[str]:
    if not sha:
        return []
    try:
        _, blob = c.pedir("GET", f"{c.ruta}/git/blobs/{sha}")
        datos = json.loads(base64.b64decode(blob.get("content") or ""))
        return [str(x) for x in datos.get("archivos", []) if isinstance(x, str)]
    except (ValueError, ErrorGitHub):
        return []


# ── programado ────────────────────────────────────────────────────────────────────────────────────────────────

def _segundos(iso: str | None) -> float | None:
    if not iso:
        return None
    try:
        return datetime.fromisoformat(iso).timestamp()
    except ValueError:
        return None


def pendientes(ahora: float | None = None) -> list[str]:
    """Destinos a los que les toca respaldo según su frecuencia (sin red; barato)."""
    ahora = time.time() if ahora is None else ahora
    datos, estado = _leer(), _estado()
    destinos = ([GENERAL] if datos[GENERAL] else []) + list(datos["sistemas"])
    salida = []
    for destino in destinos:
        cfg = datos[GENERAL] if destino == GENERAL else datos["sistemas"][destino]
        frecuencia = cfg.get("frecuencia", "manual")
        if frecuencia == "manual":
            continue
        e = estado.get(_clave(destino)) or {}
        intento, ok = _segundos(e.get("intento")), _segundos(e.get("ultimo_ok"))
        if e.get("resultado") == "error" and intento and ahora - intento < ESPERA_TRAS_ERROR:
            continue
        try:
            cambio = huella(destino) != e.get("huella")
        except (ValueError, FileNotFoundError, OSError):
            continue
        if not cambio:
            continue
        if frecuencia == "cambio":
            if not intento or ahora - intento >= ESPERA_CAMBIO:
                salida.append(destino)
        elif not ok or ahora - ok >= PERIODO[frecuencia]:
            salida.append(destino)
    return salida


def _cerrojo() -> Path | None:
    ruta = casa.privada() / CERROJO
    try:
        if ruta.exists() and time.time() - ruta.stat().st_mtime > 600:
            ruta.unlink(missing_ok=True)   # un respaldo que murió a medias
        fd = os.open(ruta, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        return ruta
    except OSError:
        return None


def si_toca(motivo: str = "programado") -> list[dict]:
    """Hace los respaldos pendientes (uno a la vez en este equipo). Nunca lanza: devuelve el resultado de cada uno."""
    destinos = pendientes()
    if not destinos:
        return []
    cerrojo = _cerrojo()
    if not cerrojo:
        return []
    salida = []
    try:
        for destino in destinos:
            try:
                r = respaldar(destino, motivo)
                salida.append({"destino": destino, "ok": True, "commit": r["commit"]})
            except (ErrorGitHub, ValueError, FileNotFoundError, OSError) as e:
                salida.append({"destino": destino, "ok": False, "error": casa.mensaje_de_error(e)})
    finally:
        cerrojo.unlink(missing_ok=True)
    return salida


def lanzar_en_fondo() -> bool:
    """Si toca algún respaldo, lo hace en otro proceso (la CLI no espera). False si no tocaba o no se pudo lanzar."""
    if os.environ.get("UXYNGRAPHAR_SIN_RESPALDO_AUTO"):
        return False
    try:
        if not pendientes():
            return False
    except (OSError, ValueError):
        return False
    orden = [sys.executable, str(Path(__file__).resolve().with_name("uxyngraphar.py")), "respaldo", "si-toca"]
    opciones: dict = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "close_fds": True}
    if os.name == "nt":
        opciones["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        opciones["start_new_session"] = True
    try:
        subprocess.Popen(orden, **opciones)  # noqa: S603 - el propio kit con argumentos fijos
    except OSError:
        return False
    return True


def vigilar(intervalo: int = 60) -> None:
    """Mientras el panel está abierto: cada `intervalo` segundos hace los respaldos que tocan (hilo en segundo plano)."""
    import threading

    def bucle() -> None:
        while True:
            time.sleep(intervalo)
            try:
                si_toca()
            except Exception:  # noqa: BLE001, S110 - un fallo del respaldo nunca tumba el panel; queda en su estado
                pass

    threading.Thread(target=bucle, daemon=True, name="uxy-respaldo-github").start()
