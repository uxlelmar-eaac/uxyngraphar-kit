"""Validación transversal de piezas, núcleo y completitud del manifiesto."""

from __future__ import annotations

import re
from pathlib import Path

import especificacion as esp

base = esp.base
MARCADOR = re.compile(r"\{\{[^}]*\}\}")
REGLA_NUMERADA = re.compile(r"^\d+\. \S", re.M)
SECCIONES_SISTEMA = ("Qué resuelve", "Problemas que cubre", "Fuera de alcance", "Cuándo usarlo", "Entradas y salidas")
SECCIONES_MEMORIAS = ("Qué recordar", "Qué no recordar")
SECCIONES_LIMITES = ("Cuándo detenerse y preguntar",)
# Piezas que conviene tener según la familia (solo avisos).
RECOMENDADAS = {
    "arquitectura": ("proceso", "componentes", "ejemplos"),
    "codigo": ("herramientas", "ejemplos"),
    "seguridad": ("proceso", "herramientas"),
    "proceso": ("proceso", "skills"),
    "documentacion": ("proceso", "plantillas"),
    "producto": ("proceso", "referencia"),
    "plataforma": ("proceso",),
}
COMUNES = ("cambios",)
MAX_PROBLEMAS = 5
AVISO_SIN_DECLARAR = "carpeta propia sin declarar en «extensiones»"


def secciones(texto: str) -> set[str]:
    return {linea[3:].strip() for linea in texto.splitlines() if linea.startswith("## ")}


def leer(ruta: Path) -> str:
    return ruta.read_text(encoding="utf-8")


def _faltan_secciones(rel: str, texto: str, requeridas: tuple[str, ...]) -> list[str]:
    presentes = secciones(texto)
    return [f"{rel}: falta la sección «## {s}»" for s in requeridas if s not in presentes]


def _titulo(rel: str, texto: str, esperado: str | None = None) -> list[str]:
    primera = texto.lstrip().split("\n", 1)[0]
    if not primera.startswith("# "):
        return [f"{rel}: la primera línea es «# {esperado or '<título>'}»"]
    if esperado and primera[2:].strip() != esperado:
        return [f"{rel}: la primera línea es «# {esperado}»"]
    return []


def _marcadores(rel: str, texto: str) -> list[str]:
    return [f"{rel}: marcadores sin rellenar ({', '.join(sorted(set(MARCADOR.findall(texto)))[:3])})"] if MARCADOR.search(texto) else []


def skills_declaradas(carpeta: Path) -> dict[str, dict]:
    salida = {}
    raiz = carpeta / base.PIEZAS["skills"]
    if raiz.is_dir():
        for d in sorted(raiz.iterdir()):
            if d.is_dir() and (d / "SKILL.md").is_file():
                salida[d.name] = base.leer_frontmatter(leer(d / "SKILL.md"))[0]
    return salida


def validar(carpeta: Path, m: dict) -> tuple[list[str], list[str]]:
    """Errores y avisos de todas las piezas declaradas, de la estructura de primer nivel y de la especialización."""
    from . import pieces as piezas

    carpeta = Path(carpeta)
    errores, avisos = [], []
    declaradas = [p for p in m.get("piezas") or [] if p in base.PIEZAS]
    extensiones = base.extensiones_declaradas(m)
    if base.extensiones_en_lista(m.get("extensiones")):
        avisos.append(f"extensiones: es una lista; debe ser un objeto {{\"carpeta\": \"para qué sirve\"}}, p. ej. "
                      f"{base.ejemplo_extensiones(m.get('extensiones'))}. «uxyngraphar indice-sistema {m.get('id')}» la convierte "
                      "sola; tus carpetas no se tocan")
    for pieza in declaradas:
        if not (carpeta / base.PIEZAS[pieza]).exists():
            errores.append(f"pieza «{pieza}»: declarada pero falta {base.PIEZAS[pieza]}")
            continue
        e, a = piezas.VALIDADORES[pieza](carpeta, m)
        errores += e
        avisos += a
    for pieza, ruta in base.PIEZAS.items():
        if pieza not in declaradas and (carpeta / ruta).exists():
            errores.append(f"{ruta}: existe pero «{pieza}» no está en «piezas»")
    for ruta in extensiones:
        if not (carpeta / ruta.strip("/")).exists():
            errores.append(f"extensiones.{ruta}: declarada pero no existe")
    for nombre in sin_declarar(carpeta, m):
        avisos.append(f"{nombre}: {AVISO_SIN_DECLARAR}; se declara sola al regenerar el índice («uxyngraphar indice-sistema "
                      f"{m.get('id')}») o añade a «extensiones» \"{nombre}\": \"para qué sirve\". Tu carpeta no se toca; "
                      "al publicar tiene que estar declarada")
    avisos += especializacion(carpeta, m, declaradas)
    return errores, avisos


def sin_declarar(carpeta: Path, m: dict) -> list[str]:
    """Entradas de primer nivel que no son núcleo, pieza estándar ni extensión declarada (las propias de la persona)."""
    permitidos = base.RESERVADOS | {k.strip("/") for k in base.extensiones_declaradas(m)}
    return [p.name for p in sorted(Path(carpeta).iterdir())
            if p.name not in permitidos and not base.IGNORAR.search(p.name) and not p.name.startswith(".")]


def especializacion(carpeta: Path, m: dict, declaradas: list[str]) -> list[str]:
    avisos = []
    problemas = base.ids_problemas(m)
    if len(problemas) > MAX_PROBLEMAS:
        avisos.append(f"alcance: {len(problemas)} problemas (más de {MAX_PROBLEMAS}); posible sistema generalista, valora dividirlo")
    cubiertos = set()
    if "skills" in declaradas:
        for fm in skills_declaradas(carpeta).values():
            cubiertos |= set(fm.get("resuelve") or [])
    if "proceso" in declaradas:
        for fase in m.get("proceso") or []:
            ruta = carpeta / "proceso" / f"{fase}.md"
            if ruta.is_file():
                cubiertos |= set(base.leer_frontmatter(leer(ruta))[0].get("resuelve") or [])
    if "skills" in declaradas or "proceso" in declaradas:
        for p in sorted(problemas - cubiertos):
            avisos.append(f"alcance: el problema «{p}» no lo cubre ninguna fase ni skill")
    faltan = [p for p in (*RECOMENDADAS.get(m.get("familia"), ()), *COMUNES) if p not in declaradas]
    if faltan:
        avisos.append(f"completitud: piezas recomendadas para «{m.get('familia')}» que faltan: {', '.join(faltan)}")
    return avisos


def completitud(carpeta: Path, m: dict) -> dict:
    """Resumen para `validar --completitud`: piezas presentes, recomendadas que faltan y extensiones."""
    declaradas = [p for p in m.get("piezas") or [] if p in base.PIEZAS]
    recomendadas = [*RECOMENDADAS.get(m.get("familia"), ()), *COMUNES]
    return {"piezas": declaradas, "faltan_recomendadas": [p for p in recomendadas if p not in declaradas],
            "otras_disponibles": [p for p in base.PIEZAS if p not in declaradas and p not in recomendadas],
            "extensiones": sorted(k.strip("/") for k in base.extensiones_declaradas(m)), "problemas": sorted(base.ids_problemas(m))}


def limites_y_permisos(carpeta: Path, m: dict) -> list[str]:
    """Errores de limites.uxyn.md (reglas numeradas y «Cuándo detenerse y preguntar») y permisos.uxyn.md (bloque al día y
    scripts de «permisos.acciones» que existen)."""
    import uxyn_permisos as permisos
    errores = []
    ruta = carpeta / base.LIMITES
    if ruta.is_file():
        texto = leer(ruta)
        errores += _titulo(base.LIMITES, texto, "Límites")
        if not REGLA_NUMERADA.search(texto):
            errores.append(f"{base.LIMITES}: al menos una regla numerada («1. …»)")
        errores += _faltan_secciones(base.LIMITES, texto, SECCIONES_LIMITES)
        errores += _marcadores(base.LIMITES, texto)
    ruta = carpeta / base.PERMISOS
    if ruta.is_file():
        texto = leer(ruta)
        errores += _titulo(base.PERMISOS, texto, "Permisos")
        errores += _marcadores(base.PERMISOS, texto)
        if not permisos.al_dia(carpeta):
            errores.append(f"{base.PERMISOS}: el bloque de permisos no corresponde al manifiesto; "
                           f"ejecuta «uxyngraphar indice-sistema {m['id']}»")
    errores += [f"permisos.acciones: no existe {s}" for s in permisos.scripts_que_faltan(carpeta, m, esp.COMUN)]
    return errores


def nucleo(carpeta: Path, m: dict) -> list[str]:
    """Errores de sistema.uxyn.md, memorias.uxyn.md, limites.uxyn.md, permisos.uxyn.md, readme.uxyn.md y marcadores en el núcleo."""
    errores = []
    ruta = carpeta / base.DESCRIPCION
    if ruta.is_file():
        texto = leer(ruta)
        errores += _titulo(base.DESCRIPCION, texto, m.get("titulo"))
        errores += _faltan_secciones(base.DESCRIPCION, texto, SECCIONES_SISTEMA)
        errores += _marcadores(base.DESCRIPCION, texto)
        for p in sorted(base.ids_problemas(m)):
            if f"`{p}`" not in texto:
                errores.append(f"{base.DESCRIPCION}: «Problemas que cubre» no menciona `{p}`")
    ruta = carpeta / base.MEMORIAS
    if ruta.is_file():
        texto = leer(ruta)
        errores += _titulo(base.MEMORIAS, texto, "Memorias")
        errores += _faltan_secciones(base.MEMORIAS, texto, SECCIONES_MEMORIAS)
        errores += _marcadores(base.MEMORIAS, texto)
    errores += limites_y_permisos(carpeta, m)
    for rel in (base.ENTRADA, base.MANIFIESTO):
        if (carpeta / rel).is_file():
            errores += _marcadores(rel, leer(carpeta / rel))
    return errores