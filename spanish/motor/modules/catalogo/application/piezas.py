"""Validadores de las piezas estándar: uno por pieza, registrados en VALIDADORES.

Cada validador recibe (carpeta del sistema, manifiesto) y devuelve (errores, avisos). Solo se ejecuta si la pieza está
declarada en «piezas». Añadir una pieza estándar al protocolo = añadir su ruta en `uxyn_base.PIEZAS` y su validador aquí.
"""

from __future__ import annotations

import re
from pathlib import Path
from collections.abc import Callable

import especificacion as esp

base = esp.base
Resultado = tuple[list[str], list[str]]
from .piezas_validacion import (  # noqa: E402
    MARCADOR,
    RECOMENDADAS,
    _faltan_secciones,
    _marcadores,
    _titulo,
    completitud,
    especializacion,
    leer,
    nucleo,
    secciones,
    skills_declaradas,
    validar,
)
SECCIONES_FASE = ("Objetivo", "Pasos", "Criterio de salida")
SECCIONES_SKILL = ("Cuándo usarla", "Pasos")
SECCIONES_SKILL_RECOMENDADAS = ("Cuándo no usarla", "Entradas", "Validación", "Resultado")
RIESGO_CURL_PIPE = re.compile(r"curl\s+[^\n]*\|\s*(?:ba)?sh|wget\s+[^\n]*\|\s*(?:ba)?sh", re.I)
RIESGO_SECRETO_LITERAL = re.compile(
    r"(?:api[_-]?key|secret|password|passwd|token)\s*[:=]\s*['\"]?[A-Za-z0-9_\-/+=]{12,}",
    re.I,
)
RIESGO_PEM = re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")


def _md(carpeta: Path, rel: str) -> list[Path]:
    return sorted(p for p in (carpeta / rel).rglob("*.md") if p.is_file())


def _referencias_problemas(rel: str, valores, conocidos: set[str]) -> list[str]:
    if valores in (None, ""):
        return []
    if not isinstance(valores, list):
        return [f"{rel}: «resuelve» es una lista de ids de alcance.problemas"]
    return [f"{rel}: «resuelve» cita «{v}», que no está en alcance.problemas" for v in valores if v not in conocidos]


def proceso(carpeta: Path, m: dict) -> Resultado:
    errores, avisos = [], []
    fases = m.get("proceso") or []
    conocidos = base.ids_problemas(m)
    disponibles = set(skills_declaradas(carpeta)) if "skills" in (m.get("piezas") or []) else set()
    for fase in fases:
        rel = f"proceso/{fase}.md"
        if not (carpeta / rel).is_file():
            errores.append(f"{rel}: la fase está en «proceso» pero falta su archivo")
            continue
        texto = leer(carpeta / rel)
        fm, cuerpo = base.leer_frontmatter(texto)
        if fm.get("fase") != fase:
            errores.append(f"{rel}: el frontmatter dice «fase: {fm.get('fase')}», debe ser «{fase}»")
        errores += _titulo(rel, cuerpo) + _faltan_secciones(rel, cuerpo, SECCIONES_FASE)
        errores += _referencias_problemas(rel, fm.get("resuelve"), conocidos)
        citadas = fm.get("skills") or []
        if not isinstance(citadas, list):
            errores.append(f"{rel}: «skills» es una lista de nombres de skills/")
        else:
            errores += [f"{rel}: cita la skill «{s}», que no existe en skills/" for s in citadas if s not in disponibles]
        avisos += _marcadores(rel, cuerpo)
    sobrantes = sorted(p.stem for p in (carpeta / "proceso").glob("*.md") if p.stem not in fases)
    errores += [f"proceso/{s}.md: no está en «proceso» del manifiesto (añádelo o bórralo)" for s in sobrantes]
    return errores, avisos


def _avisos_calidad_skill(rel: str, fm: dict, cuerpo: str, texto: str) -> list[str]:
    """Avisos de calidad (no rompen el protocolo): secciones recomendadas y riesgos evidentes."""
    avisos = []
    presentes = secciones(cuerpo)
    for s in SECCIONES_SKILL_RECOMENDADAS:
        if s not in presentes:
            avisos.append(f"{rel}: falta la sección recomendada «## {s}»")
    desc = fm.get("description") if isinstance(fm.get("description"), str) else ""
    if desc and len(desc.strip()) < 24:
        avisos.append(f"{rel}: «description» muy corta (di qué hace y cuándo usarla)")
    if RIESGO_CURL_PIPE.search(texto):
        avisos.append(f"{rel}: indicio de descarga piped a shell (curl|sh / wget|sh); documenta el pin o elimínalo")
    if RIESGO_SECRETO_LITERAL.search(texto) or RIESGO_PEM.search(texto):
        avisos.append(f"{rel}: indicio de secreto o clave literal; usa variables o datos de prueba marcados")
    return avisos


def skills(carpeta: Path, m: dict) -> Resultado:
    errores, avisos = [], []
    conocidos = base.ids_problemas(m)
    raiz = carpeta / "skills"
    nombres = [d for d in sorted(raiz.iterdir()) if d.is_dir() and not base.IGNORAR.search(d.name)]
    if not nombres:
        errores.append("skills/: al menos una skill (skills/<nombre>/SKILL.md)")
    for d in nombres:
        rel = f"skills/{d.name}/SKILL.md"
        if not base.ID_VALIDO.match(d.name):
            errores.append(f"skills/{d.name}: nombre kebab-case")
        if not (d / "SKILL.md").is_file():
            errores.append(f"{rel}: falta")
            continue
        texto = leer(d / "SKILL.md")
        fm, cuerpo = base.leer_frontmatter(texto)
        if fm.get("name") != d.name:
            errores.append(f"{rel}: «name» debe ser «{d.name}»")
        if not isinstance(fm.get("description"), str) or not fm["description"].strip():
            errores.append(f"{rel}: «description» obligatoria (qué hace y cuándo usarla)")
        errores += _titulo(rel, cuerpo) + _faltan_secciones(rel, cuerpo, SECCIONES_SKILL)
        if not fm.get("resuelve"):
            avisos.append(f"{rel}: sin «resuelve» (¿qué problema del alcance atiende?)")
        errores += _referencias_problemas(rel, fm.get("resuelve"), conocidos)
        avisos += _avisos_calidad_skill(rel, fm, cuerpo, texto)
        avisos += _marcadores(rel, texto)
    for f in sorted(p for p in raiz.iterdir() if p.is_file()):
        errores.append(f"skills/{f.name}: en skills/ solo van carpetas skills/<nombre>/")
    return errores, avisos


def componentes(carpeta: Path, m: dict) -> Resultado:
    texto = leer(carpeta / "COMPONENTES.md")
    errores = _titulo("COMPONENTES.md", texto, "Componentes")
    if not secciones(texto):
        errores.append("COMPONENTES.md: una sección «## <componente>» por componente")
    return errores, _marcadores("COMPONENTES.md", texto)


def es_herramienta(script: Path) -> bool:
    return "__main__" in leer(script)


def herramientas(carpeta: Path, m: dict) -> Resultado:
    texto = leer(carpeta / "HERRAMIENTAS.md")
    avisos = _marcadores("HERRAMIENTAS.md", texto)
    for script in sorted((carpeta / base.SCRIPTS).glob("*.py")):
        if es_herramienta(script) and script.name not in texto:
            avisos.append(f"HERRAMIENTAS.md: no documenta scripts/{script.name}")
    return _titulo("HERRAMIENTAS.md", texto, "Herramientas"), avisos


def andamiaje(carpeta: Path, m: dict) -> Resultado:
    errores = []
    declaradas = set(m.get("andamiaje") or {})
    raiz = carpeta / "andamiaje"
    presentes = {d.name for d in raiz.iterdir() if d.is_dir()}
    for v in sorted(declaradas - presentes):
        errores.append(f"andamiaje/{v}/: la variante está en el manifiesto pero falta su carpeta")
    for v in sorted(presentes - declaradas):
        errores.append(f"andamiaje/{v}/: carpeta sin variante en «andamiaje» del manifiesto")
    for v in sorted(declaradas & presentes):
        if not any(p.is_file() for p in (raiz / v).rglob("*")):
            errores.append(f"andamiaje/{v}/: vacía")
    for p in sorted(raiz.rglob("*")):
        if p.is_file() and p.suffix not in (".md", ".plantilla") and not base.IGNORAR.search(p.as_posix()):
            errores.append(f"{p.relative_to(carpeta).as_posix()}: los archivos del andamiaje que no son .md llevan el sufijo "
                           f"«.plantilla» (el typecheck y los linters del proyecto los tomarían por código)")
    return errores, []


def _carpeta_con_md(nombre: str) -> Callable[[Path, dict], Resultado]:
    def validar(carpeta: Path, m: dict) -> Resultado:
        archivos = _md(carpeta, nombre)
        if not archivos:
            return [f"{nombre}/: al menos un archivo .md"], []
        avisos = []
        if nombre != "plantillas":
            for p in archivos:
                avisos += _marcadores(p.relative_to(carpeta).as_posix(), leer(p))
        return [], avisos
    return validar


def pruebas(carpeta: Path, m: dict) -> Resultado:
    if not list((carpeta / "pruebas").glob("test_*.py")):
        return ["pruebas/: al menos un test_*.py (unittest, solo librería estándar)"], []
    return [], []


def cambios(carpeta: Path, m: dict) -> Resultado:
    texto = leer(carpeta / "CHANGELOG.md")
    avisos = [] if f"## {m.get('version')}" in texto else [f"CHANGELOG.md: sin entrada «## {m.get('version')}»"]
    return _titulo("CHANGELOG.md", texto, "Cambios"), avisos + _marcadores("CHANGELOG.md", texto)


VALIDADORES: dict[str, Callable[[Path, dict], Resultado]] = {
    "proceso": proceso,
    "skills": skills,
    "componentes": componentes,
    "herramientas": herramientas,
    "andamiaje": andamiaje,
    "plantillas": _carpeta_con_md("plantillas"),
    "referencia": _carpeta_con_md("referencia"),
    "ejemplos": _carpeta_con_md("ejemplos"),
    "pruebas": pruebas,
    "cambios": cambios,
}

from .piezas_validacion import AVISO_SIN_DECLARAR, COMUNES, MAX_PROBLEMAS, limites_y_permisos, sin_declarar  # noqa: E402
