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


def _segundos(iso: str | None) -> float | None:
    if not iso:
        return None
    try:
        return datetime.fromisoformat(iso).timestamp()
    except ValueError:
        return None

from .respaldo_github import (  # noqa: E402
    ErrorGitHub,
    _Cliente,
    _cfg,
    _clave,
    _estado,
    _explicar,
    _guardar_estado,
    _leer,
    _repo,
    _sin_escritura,
    repo_de_url,
)

