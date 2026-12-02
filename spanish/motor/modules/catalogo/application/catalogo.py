"""Catálogo de sistemas (fuente en `sistemas-de-gobernanza/<id>/`): listar, crear, editar, versionar y construir.

Editar un sistema solo ocurre aquí. Cada sistema fuente es completo; construido = fuente + integridad.uxyn.json.
"""
from __future__ import annotations
import json
import shutil
from pathlib import Path
import casa
import entrada
import especificacion as esp
import nomenclatura
base = esp.base
NIVELES = ("mayor", "menor", "parche")
def kit_instalado() -> bool:
    """True si este motor es una versión instalada (versiones/X.Y.Z/ con su marca), no el repositorio del kit."""
    return esp.KIT.parent.name == "versiones" and (esp.KIT / ".completa").is_file()
def catalogo(raiz: Path | None = None) -> Path:
    """Carpeta del catálogo local, donde escriben `crear`, `generar desde --aplicar`, el Creador y el Taller: `raiz` si
    se da; si no, UXYNGRAPHAR_CATALOGO o «catalogo_local» de casa.json; si no, en una versión instalada,
    `<carpeta de uxyngraphar>/catalogo/` (fuera de versiones/: sobrevive a reparar, actualizar y cambiar de versión) y,
    en el repositorio del kit, su `sistemas-de-gobernanza/`."""
    if raiz:
        return Path(raiz)
    home = str(casa.carpeta())
    return Path(casa.ar.carpeta_catalogo_autor(home, None if kit_instalado() else str(esp.CATALOGO)))
def _sistemas(raiz: Path | None) -> dict[str, tuple[Path, dict]]:
    c = catalogo(raiz)
    if not c.is_dir():
        return {}
    # tiene_manifiesto migra sistema.json/README.md… → *.uxyn.* antes de listar (catálogos previos al sello .uxyn).
    return {d.name: (d, base.leer_manifiesto(d)) for d in sorted(c.iterdir())
            if d.is_dir() and not d.name.startswith(("_", ".", "!")) and base.tiene_manifiesto(d)}
def versiones(raiz: Path | None = None) -> dict[str, str]:
    """Versión de cada sistema del catálogo, sin validarlos (para comparar con lo instalado)."""
    return {pid: m.get("version", "?") for pid, (_, m) in _sistemas(raiz).items()}
def listar(raiz: Path | None = None) -> list[dict]:
    """Manifiestos del catálogo (con «errores» de validación y nomenclatura, «avisos» y status «heredados»)."""
    sistemas = _sistemas(raiz)
    nombres = nomenclatura.revisar_catalogo(sistemas)
    salida = []
    for pid, (carpeta, m) in sistemas.items():
        errores, heredados = nombres[pid]
        m["errores"] = esp.validar_sistema(carpeta) + [f"nomenclatura: {e}" for e in errores]
        m["avisos"] = esp.avisos_sistema(carpeta)
        m["heredados"] = heredados
        salida.append(m)
    return salida
def carpeta(pid: str, raiz: Path | None = None) -> Path:
    if not base.ID_VALIDO.match(pid):
        raise ValueError(f"id inválido «{pid}»")
    c = catalogo(raiz) / pid
    if not base.tiene_manifiesto(c):
        raise FileNotFoundError(f"el catálogo no tiene el sistema «{pid}»")
    return c
PIEZAS_AL_CREAR = ("proceso", "skills", "herramientas", "plantillas", "referencia", "ejemplos", "pruebas", "cambios")
PIEZAS_MINIMAS = ("plantillas", "pruebas", "cambios")   # pruebas de serie (M-07)
SEMILLAS = esp.PLANTILLA / "piezas"
FRAGMENTO = "manifiesto.json"
def _escribir_manifiesto(c: Path, m: dict) -> None:
    (c / base.MANIFIESTO).write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
def crear(pid: str, titulo: str, descripcion: str = "", raiz: Path | None = None, familia: str = "proceso",
          piezas: list[str] | tuple[str, ...] | None = None) -> Path:
    """Sistema nuevo (versión 0.1.0): núcleo de `_base` más las `piezas` pedidas, con nombres según NOMENCLATURA.md.

    Deja marcadores {{…}} en el núcleo (sistema.uxyn.md y alcance): el sistema no valida hasta que el autor los rellena.
    """
    piezas = list(PIEZAS_AL_CREAR if piezas is None else piezas)
    errores = nomenclatura.problemas_id(pid) + nomenclatura.problemas_titulo(pid, titulo)
    if familia not in nomenclatura.NORMA["familias"]:
        errores.append(f"familia «{familia}»: una de {', '.join(nomenclatura.NORMA['familias'])}")
    errores += [f"pieza «{p}»: una de {', '.join(base.PIEZAS)}" for p in piezas if p not in base.PIEZAS]
    sistemas = _sistemas(raiz)
    errores += [f"id «{pid}»: choca con «{otro}» (uno es prefijo del otro)" for otro in sistemas
                if otro != pid and (otro.startswith(pid + "-") or pid.startswith(otro + "-"))]
    if errores:
        raise ValueError("; ".join(errores))
    c = catalogo(raiz) / pid
    if c.exists():
        raise FileExistsError(f"ya existe {c}")
    shutil.copytree(esp.PLANTILLA, c, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "piezas"))
    try:
        m = base.leer_manifiesto(c)
        resto = {k: v for k, v in m.items() if k not in ("id", "titulo", "descripcion", "familia", "activacion")}
        _escribir_manifiesto(c, {"manifiesto_formato": m["manifiesto_formato"], "id": pid, "version": m["version"], "titulo": titulo,
                                 "descripcion": descripcion or titulo, "familia": familia, **resto,
                                 "activacion": [pid, pid.replace("-", " ")]})
        for nombre in (base.ENTRADA, base.DESCRIPCION, base.MEMORIAS, base.LIMITES, base.PERMISOS):
            ruta = c / nombre
            ruta.write_text(ruta.read_text(encoding="utf-8").replace("{{titulo}}", titulo).replace("{{id}}", pid), encoding="utf-8")
        usados = {d.get("prefijo") for _, mm in sistemas.values() for d in mm.get("fichas", {}).values()}
        for p in piezas:
            _agregar_pieza(c, p, usados)
        entrada.actualizar(c)
    except BaseException:
        shutil.rmtree(c, ignore_errors=True)   # sin restos a medias: reintentar no choca con «ya existe»
        raise
    return c
def _es_nucleo(pieza: str) -> None:
    if pieza == "limites":
        raise ValueError(f"«limites» ya no es una pieza: {base.LIMITES} es parte del núcleo de todo sistema")
def _agregar_pieza(c: Path, pieza: str, usados: set | None = None) -> None:
    m = base.leer_manifiesto(c)
    _es_nucleo(pieza)
    if pieza not in base.PIEZAS:
        raise ValueError(f"pieza «{pieza}»: una de {', '.join(base.PIEZAS)}")
    if pieza in (m.get("piezas") or []) or (c / base.PIEZAS[pieza]).exists():
        raise FileExistsError(f"{m['id']}: ya tiene la pieza «{pieza}»")
    semilla = SEMILLAS / pieza
    for origen in sorted(semilla.rglob("*")):
        rel = origen.relative_to(semilla)
        if origen.is_file() and rel.as_posix() != FRAGMENTO and not base.IGNORAR.search(rel.as_posix()):
            destino = c / rel
            destino.parent.mkdir(parents=True, exist_ok=True)
            texto = origen.read_text(encoding="utf-8")
            destino.write_text(texto.replace("{{version}}", m["version"]) if pieza == "cambios" else texto, encoding="utf-8")
    fragmento = json.loads((semilla / FRAGMENTO).read_text(encoding="utf-8")) if (semilla / FRAGMENTO).is_file() else {}
    if pieza == "plantillas":
        tipo = nomenclatura.singular(m["id"].split("-")[0])
        (ficha,) = fragmento["fichas"].values()
        ficha.update(prefijo=nomenclatura.proponer_prefijo(m["id"], usados or set()), plantilla=f"plantillas/{tipo}.md")
        (c / "plantillas" / "ficha.md").rename(c / "plantillas" / f"{tipo}.md")
        fragmento = {"fichas": {tipo: ficha}}
    orden = list(base.PIEZAS)
    m["piezas"] = sorted([*(m.get("piezas") or []), pieza], key=orden.index)
    for clave, valor in fragmento.items():
        m.setdefault(clave, valor)
    _escribir_manifiesto(c, m)
def agregar_pieza(pid: str, pieza: str, raiz: Path | None = None) -> list[str]:
    """Añade una pieza estándar desde `_base` (con marcadores para rellenar); devuelve los errores del sistema después."""
    c = carpeta(pid, raiz)
    usados = {d.get("prefijo") for otro, (_, mm) in _sistemas(raiz).items() if otro != pid for d in mm.get("fichas", {}).values()}
    _agregar_pieza(c, pieza, usados)
    entrada.actualizar(c)
    return esp.validar_sistema(c)
def quitar_pieza(pid: str, pieza: str, raiz: Path | None = None) -> list[str]:
    """Retira una pieza (su ruta y su entrada en el manifiesto); devuelve los errores del sistema después."""
    c = carpeta(pid, raiz)
    m = base.leer_manifiesto(c)
    _es_nucleo(pieza)
    if pieza not in (m.get("piezas") or []):
        raise ValueError(f"{pid}: no tiene la pieza «{pieza}»")
    if pieza == "plantillas" and m.get("fichas"):
        raise ValueError(f"{pid}: «fichas» usa plantillas/; quita los tipos de ficha del manifiesto antes")
    ruta = c / base.PIEZAS[pieza]
    if ruta.is_dir():
        shutil.rmtree(ruta)
    elif ruta.exists():
        ruta.unlink()
    m["piezas"] = [p for p in m["piezas"] if p != pieza]
    if pieza in ("proceso", "andamiaje"):
        m.pop(pieza, None)
    _escribir_manifiesto(c, m)
    entrada.actualizar(c)
    return esp.validar_sistema(c)
MAX_VISTA_BINARIO = 3 * 1024 * 1024
IMAGENES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp",
            ".svg": "image/svg+xml", ".ico": "image/x-icon", ".bmp": "image/bmp"}
NOTA_POR_DEFECTO = "Describe aquí qué cambió en esta versión."

from .catalogo_normalizar import normalizar_extensiones, indice_sistema, declarar_extension, completitud, _ruta_segura, archivos, leer_archivo, abrir_archivo, abrir_en, reloj, reloj_en, guardar_archivo, borrar_archivo, _protegido, renombrar_archivo, borrar_carpeta_de_sistema, anotar_version, versionar, sincronizar_comun, construir  # noqa: E402

