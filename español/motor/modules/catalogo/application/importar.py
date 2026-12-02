"""Importar sin perder nada: un zip, varios archivos o una carpeta se adaptan al esqueleto completo de un sistema.

Primero se crea el esqueleto de serie (`catalogo.crear`: núcleo, prompts/, config/ y las piezas con contenido de
arranque) y después se colocan encima los archivos de la persona:

  - los reconocibles van a su sitio (readme.uxyn.md, limites.uxyn.md… en la raíz; `docs/` → `referencia/`, `templates/` →
    `plantillas/`, prompts sueltos → `prompts/`, configuraciones sueltas → `config/`…) y sustituyen al de la base;
  - `sistema.uxyn.json` y los JSON de `config/` que chocan con los de la base se fusionan: los valores de la persona mandan;
  - todo lo demás se conserva en su ruta relativa original (con el nombre saneado a ASCII sin espacios si hace falta),
    incluidos los binarios;
  - lo que la construcción añade sola (`integridad.uxyn.json`, `scripts/comun/`) se guarda en `importado/` en vez de tirarlo.

Solo se ignora basura de sistema (`__MACOSX/`, `.DS_Store`, `__pycache__/`, `*.pyc`, `.git/`), y se dice cuál.
Devuelve el resumen: qué se mapeó, qué puso la base, qué se conservó tal cual, qué se fusionó y qué se renombró.
"""
from __future__ import annotations
import base64
import io
import json
import re
import shutil
import stat
import tempfile
import unicodedata
import zipfile
from pathlib import Path
import catalogo
import entrada
import especificacion as esp
import nomenclatura
base = esp.base
MAX_ARCHIVOS = 400
MAX_BYTES_TOTAL = 20 * 1024 * 1024
OCULTA = ".importando-"
BASURA = re.compile(r"(?:^|/)(?:__MACOSX|\.git|__pycache__|node_modules)(?:/|$)|(?:^|/)(?:\.DS_Store|Thumbs\.db|desktop\.ini)$|\.pyc$")
NUCLEO_RAIZ = {n.lower(): n for n in (*base.NUCLEO, "CHANGELOG.md", "HERRAMIENTAS.md", "COMPONENTES.md")}
CARPETAS = {
    "proceso": "proceso", "fases": "proceso", "flujos": "proceso", "flows": "proceso", "workflows": "proceso",
    "skills": "skills", "skill": "skills",
    "plantillas": "plantillas", "plantilla": "plantillas", "templates": "plantillas", "template": "plantillas",
    "referencia": "referencia", "referencias": "referencia", "docs": "referencia", "doc": "referencia",
    "documentacion": "referencia", "recursos": "referencia", "resources": "referencia", "reference": "referencia",
    "ejemplos": "ejemplos", "ejemplo": "ejemplos", "examples": "ejemplos", "example": "ejemplos",
    "pruebas": "pruebas", "tests": "pruebas", "test": "pruebas",
    "andamiaje": "andamiaje",
    "prompts": "prompts", "prompt": "prompts",
    "config": "config", "configs": "config", "configuracion": "config", "settings": "config", "ajustes": "config",
}
CONFIG = {".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf", ".env"}
DOCUMENTOS = {".md", ".txt", ".pdf", ".rst", ".doc", ".docx", ".odt", ".html"}
class ImportacionInvalida(ValueError):
    pass
def _seguro(nombre: str) -> bool:
    partes = nombre.replace("\\", "/").strip("/").split("/")
    return bool(nombre) and not nombre.startswith(("/", "\\")) and ":" not in partes[0] and not any(p in ("", ".", "..") for p in partes)
def desde_zip(datos: bytes) -> dict[str, bytes]:
    try:
        z = zipfile.ZipFile(io.BytesIO(datos))
    except zipfile.BadZipFile:
        raise ImportacionInvalida("el archivo no es un zip válido") from None
    salida: dict[str, bytes] = {}
    total = 0
    with z:
        for e in z.infolist():
            if e.is_dir():
                continue
            if not _seguro(e.filename):
                raise ImportacionInvalida(f"ruta no aceptada en el zip: {e.filename!r}")
            if stat.S_ISLNK(e.external_attr >> 16):
                raise ImportacionInvalida(f"enlace simbólico no aceptado: {e.filename!r}")
            if e.flag_bits & 0x1:
                raise ImportacionInvalida(f"archivo cifrado: {e.filename!r}")
            total += e.file_size
            if total > MAX_BYTES_TOTAL:
                raise ImportacionInvalida(f"demasiado grande al descomprimir (máximo {MAX_BYTES_TOTAL // (1024 * 1024)} MB)")
            salida[e.filename.replace("\\", "/")] = z.read(e)
    return salida
def desde_carpeta(ruta: Path) -> dict[str, bytes]:
    ruta = Path(ruta).expanduser().resolve()
    if not ruta.is_dir():
        raise ImportacionInvalida(f"no existe la carpeta {ruta}")
    salida, total = {}, 0
    for p in sorted(ruta.rglob("*")):
        if p.is_symlink() or not p.is_file():
            continue
        rel = p.relative_to(ruta).as_posix()
        if BASURA.search(rel):
            continue
        total += p.stat().st_size
        if total > MAX_BYTES_TOTAL:
            raise ImportacionInvalida(f"la carpeta es demasiado grande (máximo {MAX_BYTES_TOTAL // (1024 * 1024)} MB)")
        salida[ruta.name + "/" + rel] = p.read_bytes()
    return salida
def desde_lista(archivos: list[dict]) -> dict[str, bytes]:
    """[{ruta, datos (base64)} | {ruta, contenido (texto)}] → {ruta: bytes} (lo que manda el panel)."""
    salida = {}
    for a in archivos or []:
        ruta = str(a.get("ruta") or a.get("nombre") or "").replace("\\", "/")
        if not _seguro(ruta):
            raise ImportacionInvalida(f"ruta no aceptada: {ruta!r}")
        if "datos" in a:
            try:
                salida[ruta] = base64.b64decode(str(a["datos"]), validate=True)
            except ValueError:
                raise ImportacionInvalida(f"{ruta}: datos base64 no válidos") from None
        else:
            salida[ruta] = str(a.get("contenido") or "").encode("utf-8")
    if sum(len(v) for v in salida.values()) > MAX_BYTES_TOTAL:
        raise ImportacionInvalida(f"demasiado grande (máximo {MAX_BYTES_TOTAL // (1024 * 1024)} MB)")
    return salida
def _ascii(parte: str) -> str:
    t = unicodedata.normalize("NFKD", parte).encode("ascii", "ignore").decode()
    t = re.sub(r"\s+", "-", t.strip())
    t = re.sub(r"[^A-Za-z0-9._+-]", "-", t)
    t = re.sub(r"-{2,}", "-", t).strip("-")
    return t or "archivo"
def slug(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[^a-z]+", "-", t).strip("-")
    return t
def _quitar_raiz_comun(rutas: dict[str, bytes]) -> tuple[dict[str, bytes], str]:
    primeras = {r.split("/")[0] for r in rutas}
    if len(primeras) == 1 and all("/" in r for r in rutas):
        (raiz,) = primeras
        if raiz.lower() in CARPETAS:   # «prompts/uno.md» suelto: es una carpeta del sistema, no un envoltorio
            return rutas, ""
        return {r.split("/", 1)[1]: v for r, v in rutas.items()}, raiz
    return rutas, ""
def destino_de(rel: str) -> tuple[str, str]:
    """(ruta en el sistema, motivo) para un archivo importado con ruta ya saneada `rel`."""
    partes = rel.split("/")
    nombre = partes[-1]
    if rel == base.INTEGRIDAD or rel.startswith("scripts/comun/"):
        return f"importado/{rel}", "lo genera la construcción: se guarda aparte para no perderlo"
    if len(partes) == 1:
        if nombre.lower() in NUCLEO_RAIZ:
            return NUCLEO_RAIZ[nombre.lower()], "archivo del núcleo"
        sufijo = Path(nombre).suffix.lower()
        if "prompt" in nombre.lower() or sufijo == ".prompt":
            return f"prompts/{nombre}", "prompt"
        if sufijo in CONFIG:
            return f"config/{nombre}", "configuración"
        if sufijo in DOCUMENTOS:
            return f"referencia/{nombre}", "documento de consulta"
        return rel, ""
    canon = CARPETAS.get(partes[0].lower())
    if canon:
        nuevo = "/".join([canon, *partes[1:]])
        return nuevo, ("" if nuevo == rel else f"«{partes[0]}/» es «{canon}/» en un sistema de gobernanza")
    return rel, ""
def _fusionar(base_d, usuario):
    """Fusión profunda: los dicts se combinan, en todo lo demás manda el valor de la persona."""
    if isinstance(base_d, dict) and isinstance(usuario, dict):
        salida = dict(base_d)
        for k, v in usuario.items():
            salida[k] = _fusionar(base_d.get(k), v) if k in base_d else v
        return salida
    return usuario
def fusionar_manifiesto(m_base: dict, m_usuario: dict, pid: str, titulo: str) -> tuple[dict, list[str]]:
    """Manifiesto de la base + el de la persona (manda la persona) con id, título y formato del sistema creado."""
    avisos = []
    fijos = {"manifiesto_formato": m_base["manifiesto_formato"], "id": pid, "titulo": titulo}
    for k in ("id", "titulo"):
        if k in m_usuario and m_usuario[k] != fijos[k]:
            avisos.append(f"sistema.uxyn.json: «{k}» era «{m_usuario[k]}»; queda «{fijos[k]}» (el del sistema creado)")
    m = _fusionar(m_base, {k: v for k, v in m_usuario.items() if k not in fijos and k != "piezas"})
    if not base.SEMVER.match(str(m.get("version", ""))):
        m["version"] = m_base["version"]
    m.update(fijos)
    m["activacion"] = list(dict.fromkeys([*(m_base.get("activacion") or []), *(m_usuario.get("activacion") or [])]))
    m["piezas"] = sorted(set(m_base.get("piezas") or []) | {p for p in (m_usuario.get("piezas") or []) if p in base.PIEZAS},
                         key=list(base.PIEZAS).index)
    return {"manifiesto_formato": m.pop("manifiesto_formato"), "id": m.pop("id"), **m}, avisos
def _manifiesto_de(archivos: dict[str, bytes]) -> dict:
    datos = archivos.get(base.MANIFIESTO)
    if datos is None:
        return {}
    try:
        m = json.loads(datos.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return {}
    return m if isinstance(m, dict) else {}
def _titulo_de(pid: str) -> str:
    t = pid.replace("-", " ")
    return t[:1].upper() + t[1:]
MODOS = ("auto", "crear", "adaptar")
def detectar_modo(archivos: dict[str, bytes]) -> str:
    """«adaptar» si el material ya es un sistema (trae sistema.uxyn.json con id, o sistema.uxyn.md con proceso/ o skills/);
    si no, «crear» (sistema nuevo a partir de los archivos)."""
    rutas, _ = _quitar_raiz_comun({r: b"" for r in archivos})
    m = _manifiesto_de({r: archivos[r] for r in archivos if r.split("/")[-1] == base.MANIFIESTO and r.count("/") <= 1})
    if isinstance(m, dict) and m.get("id"):
        return "adaptar"
    raiz = {r.split("/")[0].lower() for r in rutas if "/" in r}
    if any(r.lower() == base.DESCRIPCION.lower() for r in rutas) and raiz & {"proceso", "skills"}:
        return "adaptar"
    return "crear"
ARRANQUE_REDUNDANTE = ("proceso", "skills", "ejemplos")

from .importar_sha import _sha, preservacion, importar, _borrar, _retirar_arranque  # noqa: E402
from .importar_solo import _solo_nucleo, _declarar_extensiones, _con_sufijo, _libre, _es_texto  # noqa: E402

