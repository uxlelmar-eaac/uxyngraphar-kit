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

def _sha(datos: bytes) -> str:
    import hashlib
    return hashlib.sha256(datos).hexdigest()


def preservacion(origenes: dict[str, bytes], destino_de_origen: dict[str, str], c: Path,
                 fusionados: set[str], regenerados: set[str]) -> dict:
    """Informe de preservación: por cada archivo de la persona, dónde quedó y si llegó byte a byte (sha256)."""
    filas = []
    for original, datos in sorted(origenes.items()):
        dest = destino_de_origen.get(original)
        ruta = c / dest if dest else None
        sha_d = _sha(ruta.read_bytes()) if ruta and ruta.is_file() else None
        sha_o = _sha(datos)
        if sha_d == sha_o:
            estado = "identico"
        elif dest in fusionados:
            estado = "fusionado"
        elif dest in regenerados:
            estado = "bloque_regenerado"
        elif sha_d is None:
            estado = "perdido"
        else:
            estado = "cambiado"
        filas.append({"origen": original, "destino": dest, "sha256_origen": sha_o, "sha256_destino": sha_d, "estado": estado})
    total = len(filas)
    conservados = sum(1 for f in filas if f["estado"] != "perdido")
    identicos = sum(1 for f in filas if f["estado"] == "identico")
    bytes_o = sum(len(v) for v in origenes.values())
    return {"total": total, "conservados": conservados, "identicos": identicos,
            "perdidos": [f["origen"] for f in filas if f["estado"] == "perdido"],
            "bytes_origen": bytes_o, "archivos": filas,
            "resumen": f"{conservados}/{total} archivos conservados ({identicos} idénticos byte a byte)"}


def importar(archivos: dict[str, bytes], pid: str = "", titulo: str = "", descripcion: str = "", familia: str = "",
             raiz: Path | None = None, aplicar: bool = True, nombre_origen: str = "", modo: str = "auto") -> dict:
    """Crea un sistema con el esqueleto completo y coloca encima `archivos` ({ruta: bytes}) sin descartar ninguno.

    `modo`: «crear» (sistema nuevo a partir de archivos: la base pone el esqueleto completo para completarlo),
    «adaptar» (el material ya es un sistema: solo se añade o adapta el núcleo; fuera del núcleo y del manifiesto no
    cambia nada) o «auto» (lo decide `detectar_modo`). Nunca toca el origen: trabaja con los bytes recibidos.
    Con `aplicar=False` no toca el catálogo: devuelve el mismo resumen como vista previa."""
    if modo not in MODOS:
        raise ImportacionInvalida(f"modo: uno de {', '.join(MODOS)}")
    if not archivos:
        raise ImportacionInvalida("no hay archivos que importar")
    ignorados = sorted(r for r in archivos if BASURA.search(r))
    archivos = {r: v for r, v in archivos.items() if not BASURA.search(r)}
    if not archivos:
        raise ImportacionInvalida("solo había archivos de sistema (.DS_Store, __MACOSX…): nada que importar")
    if len(archivos) > MAX_ARCHIVOS:
        raise ImportacionInvalida(f"demasiados archivos ({len(archivos)}; máximo {MAX_ARCHIVOS})")
    if modo == "auto":
        modo = detectar_modo(archivos)
    archivos, raiz_comun = _quitar_raiz_comun(archivos)
    prefijo_raiz = f"{raiz_comun}/" if raiz_comun else ""
    renombrados = []
    limpios: dict[str, bytes] = {}
    origen_de: dict[str, str] = {}
    for r, v in sorted(archivos.items()):
        nuevo = "/".join(_ascii(p) for p in r.split("/"))
        if nuevo != r:
            renombrados.append({"de": r, "a": nuevo})
        while nuevo in limpios:
            nuevo = _con_sufijo(nuevo)
        limpios[nuevo] = v
        origen_de[nuevo] = prefijo_raiz + r
    m_usuario = _manifiesto_de(limpios)
    pid = (pid or str(m_usuario.get("id") or "") or slug(str(m_usuario.get("titulo") or ""))
           or slug(Path(nombre_origen).stem if nombre_origen else "") or slug(raiz_comun)).strip()
    if not pid:
        raise ImportacionInvalida("indica el identificador del sistema")
    if not titulo:
        candidato = str(m_usuario.get("titulo") or "")
        titulo = candidato if candidato and not nomenclatura.problemas_titulo(pid, candidato) else _titulo_de(pid)
    if not familia:
        propia = str(m_usuario.get("familia") or "")
        familia = propia if propia in nomenclatura.NORMA["familias"] else "proceso"
    descripcion = descripcion or str(m_usuario.get("descripcion") or "") or titulo

    destino = catalogo.catalogo(raiz) / pid
    if destino.exists():
        raise FileExistsError(f"ya existe un sistema «{pid}» en tu catálogo: elige otro identificador")
    catalogo.catalogo(raiz).mkdir(parents=True, exist_ok=True)
    temporal = Path(tempfile.mkdtemp(prefix=OCULTA, dir=catalogo.catalogo(raiz)))
    try:
        c = catalogo.crear(pid, titulo, descripcion, raiz=temporal, familia=familia,
                           piezas=[] if modo == "adaptar" else None)
        de_la_base = set(base.archivos_del_sistema(c))
        m_base = base.leer_manifiesto(c)
        escritos: dict[str, str] = {}
        mapeados: list[dict] = []
        conservados: list[dict] = []
        fusionados: list[dict] = []
        avisos: list[str] = []
        for rel, datos in limpios.items():
            if rel == base.MANIFIESTO:
                continue
            dest, motivo = destino_de(rel)
            if dest in escritos:
                dest = _libre(dest, escritos, c)
            ruta = c / dest
            if dest in de_la_base and dest.startswith("config/") and dest.endswith(".json"):
                try:
                    actual = json.loads(ruta.read_text(encoding="utf-8"))
                    suyo = json.loads(datos.decode("utf-8"))
                    if isinstance(actual, dict) and isinstance(suyo, dict):
                        fusion = _fusionar(actual, suyo)
                        if fusion == suyo:   # nada que añadir: se conservan sus bytes tal cual
                            ruta.write_bytes(datos)
                        else:
                            ruta.write_text(json.dumps(fusion, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
                        de_la_base.discard(dest)
                        escritos[dest] = rel
                        fusionados.append({"de": rel, "a": dest, "motivo": "JSON fusionado con el de la base: tus valores mandan"})
                        continue
                except (UnicodeDecodeError, ValueError):
                    pass
            sustituye = dest in de_la_base
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_bytes(datos)
            de_la_base.discard(dest)
            escritos[dest] = rel
            if sustituye:
                motivo = (motivo + "; " if motivo else "") + "sustituye la versión de arranque de la base"
            (mapeados if motivo or dest != rel else conservados).append({"de": rel, "a": dest, "motivo": motivo})
        if base.MANIFIESTO in limpios:
            if m_usuario:
                m, av = fusionar_manifiesto(m_base, m_usuario, pid, titulo)
                avisos += av
                errores_m = base.validar_manifiesto(m)
                if errores_m:
                    original = _libre("config/sistema.importado.json", escritos, c)
                    (c / original).parent.mkdir(parents=True, exist_ok=True)
                    (c / original).write_bytes(limpios[base.MANIFIESTO])
                    conservados.append({"de": base.MANIFIESTO, "a": original, "motivo": "no encaja en el formato del manifiesto: guardado tal cual"})
                    avisos.append(f"sistema.uxyn.json no se pudo fusionar ({'; '.join(errores_m[:3])}): el original está en {original}")
                else:
                    catalogo._escribir_manifiesto(c, m)
                    fusionados.append({"de": base.MANIFIESTO, "a": base.MANIFIESTO, "motivo": "manifiesto fusionado con el de la base: tus valores mandan"})
            else:
                original = _libre("config/sistema.importado.json", escritos, c)
                (c / original).parent.mkdir(parents=True, exist_ok=True)
                (c / original).write_bytes(limpios[base.MANIFIESTO])
                conservados.append({"de": base.MANIFIESTO, "a": original, "motivo": "no es un JSON válido: guardado tal cual"})
            de_la_base.discard(base.MANIFIESTO)
        if modo == "adaptar":
            _solo_nucleo(c, escritos, de_la_base, m_usuario)
        else:
            _retirar_arranque(c, escritos, de_la_base)
        _declarar_extensiones(c, escritos)
        antes_bloques = {n: (c / n).read_bytes() for n in (base.ENTRADA, base.PERMISOS) if (c / n).is_file()}
        try:
            entrada.actualizar(c)
        except (OSError, ValueError, KeyError) as e:
            avisos.append(f"no se pudo regenerar el bloque de entrada: {e}")
        regenerados = {n for n, b in antes_bloques.items() if (c / n).is_file() and (c / n).read_bytes() != b}
        destino_de_origen = {origen_de[o]: d for d, o in escritos.items()}
        if base.MANIFIESTO in limpios:
            destino_de_origen[origen_de[base.MANIFIESTO]] = next(
                (x["a"] for x in conservados if x["de"] == base.MANIFIESTO), base.MANIFIESTO)
        nombres_fusionados = {x["a"] for x in fusionados}
        informe = preservacion({origen_de[k]: v for k, v in limpios.items()}, destino_de_origen, c,
                               nombres_fusionados, regenerados)
        if informe["perdidos"]:
            raise ImportacionInvalida(f"se perderían archivos: {', '.join(informe['perdidos'][:5])}")
        binarios = sorted(d for d, o in escritos.items() if not _es_texto(limpios[o]))
        if binarios:
            avisos.append(f"{len(binarios)} archivo(s) binario(s) se guardan en tu equipo; el borrador web solo admite texto")
        resumen = {
            "id": pid, "titulo": titulo, "aplicado": False, "ruta": None,
            "mapeados": mapeados, "fusionados": fusionados, "conservados": conservados,
            "de_la_base": sorted(r for r in de_la_base if not r.startswith("scripts/comun/")),
            "renombrados": renombrados, "ignorados": ignorados, "binarios": binarios,
            "archivos": base.archivos_del_sistema(c), "errores": esp.validar_sistema(c), "avisos": avisos,
            "total_importados": len(limpios), "modo": modo, "preservacion": informe,
        }
        try:
            import implementado
            resumen["implementado"] = implementado.evaluar(c)
        except Exception as e:  # noqa: BLE001 - la evaluación nunca impide importar
            avisos.append(f"no se pudo evaluar «implementado»: {e}")
        if aplicar:
            if destino.exists():
                raise FileExistsError(f"ya existe {destino}")
            c.rename(destino)
            resumen.update(aplicado=True, ruta=str(destino))
        return resumen
    finally:
        shutil.rmtree(temporal, ignore_errors=True)


def _borrar(c: Path, rel: str) -> None:
    ruta = c / rel
    if ruta.is_file():
        ruta.unlink()
        padre = ruta.parent
        while padre != c and padre.is_dir() and not any(padre.iterdir()):
            padre.rmdir()
            padre = padre.parent


def _retirar_arranque(c: Path, escritos: dict[str, str], de_la_base: set[str]) -> None:
    """Modo «crear»: si la persona ya trae fases, skills o ejemplos, el contenido de arranque de esa pieza
    (con marcadores) sobra: se retira y el proceso queda con sus fases, en el orden de su manifiesto si lo trae."""
    m = base.leer_manifiesto(c)
    cambia = False
    for pieza in ARRANQUE_REDUNDANTE:
        if not any(d.startswith(pieza + "/") for d in escritos):
            continue
        for rel in sorted(r for r in de_la_base if r.startswith(pieza + "/")):
            _borrar(c, rel)
            de_la_base.discard(rel)
            cambia = True
    if cambia and (c / "proceso").is_dir():
        presentes = sorted(p.stem for p in (c / "proceso").glob("*.md") if p.name.lower() != "readme.md")
        orden = [f for f in (m.get("proceso") or []) if f in presentes]
        m["proceso"] = orden + [f for f in presentes if f not in orden]
    if cambia:
        catalogo._escribir_manifiesto(c, m)

from .importar import (  # noqa: E402
    ARRANQUE_REDUNDANTE,
    ImportacionInvalida,
    MODOS,
    detectar_modo,
    destino_de,
    fusionar_manifiesto,
    slug,
    _ascii,
    _fusionar,
    _manifiesto_de,
    _quitar_raiz_comun,
    _titulo_de,
)
from .importar_solo import _declarar_extensiones, _es_texto, _libre, _solo_nucleo  # noqa: E402

