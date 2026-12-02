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

# Circular controlado: catalogo.py importa este módulo al final, cuando ya definió estas piezas.
from .catalogo import (  # noqa: E402
    carpeta, _escribir_manifiesto, MAX_VISTA_BINARIO, NOTA_POR_DEFECTO, IMAGENES, _sistemas,
)


def normalizar_extensiones(c: Path) -> bool:
    """«extensiones» como objeto y las carpetas propias sin declarar, declaradas con una frase provisional. Nunca mueve
    ni borra nada: solo reescribe el manifiesto. True si lo cambió."""
    import piezas
    try:
        m = base.leer_manifiesto(c)
    except (OSError, ValueError):
        return False
    valor = m.get("extensiones")
    if valor is not None and not isinstance(valor, (dict, list)):
        return False   # forma rara: lo dice el validador con el ejemplo; no se adivina
    ext = base.extensiones_declaradas(m)
    for nombre in piezas.sin_declarar(c, {**m, "extensiones": ext}):
        if base._nombre_extension(nombre):
            ext[nombre] = base.EXTENSION_PROVISIONAL
    nuevo = ext or None
    if (valor if valor not in ({}, []) else None) == nuevo:
        return False
    if nuevo:
        m["extensiones"] = nuevo
    else:
        m.pop("extensiones", None)
    _escribir_manifiesto(c, m)
    return True


def indice_sistema(pid: str, raiz: Path | None = None) -> bool:
    """Pone «extensiones» en forma (objeto; carpetas propias declaradas) y regenera el bloque de entrada del README y el
    de permisos.uxyn.md a partir del manifiesto. True si cambió algo."""
    c = carpeta(pid, raiz)
    cambio = normalizar_extensiones(c)
    return entrada.actualizar(c) or cambio


def declarar_extension(pid: str, nombre: str, para: str, raiz: Path | None = None) -> list[str]:
    """Declara (o redescribe) una carpeta o archivo propio de primer nivel en «extensiones». No toca la carpeta."""
    c = carpeta(pid, raiz)
    nombre = (nombre or "").strip().strip("/")
    para = " ".join((para or "").split())
    if not base._nombre_extension(nombre):
        raise ValueError(f"«{nombre}»: tiene que ser una carpeta o archivo de primer nivel que no sea del núcleo ni una pieza estándar")
    if not (c / nombre).exists():
        raise ValueError(f"«{nombre}» no existe en el sistema; solo se declaran carpetas o archivos que ya están")
    if not para:
        raise ValueError("falta la frase de para qué sirve")
    m = base.leer_manifiesto(c)
    ext = {k: v for k, v in base.extensiones_declaradas(m).items() if k.strip("/") != nombre}
    ext[nombre] = para
    m["extensiones"] = ext
    _escribir_manifiesto(c, m)
    entrada.actualizar(c)
    return esp.validar_sistema(c)


def completitud(pid: str, raiz: Path | None = None) -> dict:
    import piezas
    c = carpeta(pid, raiz)
    return piezas.completitud(c, base.leer_manifiesto(c))


def _ruta_segura(pid: str, rel: str, raiz: Path | None) -> Path:
    c = carpeta(pid, raiz).resolve()
    destino = (c / rel).resolve()
    if c not in destino.parents or base.IGNORAR.search(rel) or rel == base.INTEGRIDAD:
        raise ValueError(f"ruta fuera del sistema o reservada: {rel}")
    return destino


def archivos(pid: str, raiz: Path | None = None) -> list[str]:
    return base.archivos_del_sistema(carpeta(pid, raiz))


def leer_archivo(pid: str, rel: str, raiz: Path | None = None) -> str:
    return _ruta_segura(pid, rel, raiz).read_text(encoding="utf-8")


def _ruta_en(carpeta_sistema: Path, rel: str) -> Path:
    c = Path(carpeta_sistema).resolve()
    destino = (c / rel).resolve()
    if c not in destino.parents and destino != c:
        raise ValueError(f"ruta fuera del sistema: {rel}")
    if base.IGNORAR.search(rel) or rel == base.INTEGRIDAD:
        raise ValueError(f"ruta reservada: {rel}")
    if not destino.is_file():
        raise FileNotFoundError(rel)
    return destino


def abrir_en(carpeta_sistema: Path, rel: str) -> dict:
    """Igual que abrir_archivo, pero sobre una carpeta de sistema ya resuelta (catálogo o instalado)."""
    import base64
    ruta = _ruta_en(carpeta_sistema, rel)
    datos = ruta.read_bytes()
    if b"\x00" not in datos:
        try:
            return {"contenido": datos.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")}
        except UnicodeDecodeError:
            pass
    tipo = IMAGENES.get(ruta.suffix.lower(), "application/octet-stream")
    salida = {"binario": True, "tamano": len(datos), "tipo": tipo}
    if tipo.startswith("image/") and tipo != "image/svg+xml" and len(datos) <= MAX_VISTA_BINARIO:
        salida["datos"] = base64.b64encode(datos).decode("ascii")
    return salida


def reloj_en(carpeta_sistema: Path) -> dict:
    """mtimes de cada archivo del sistema: para el espejo en vivo del panel sin reenviar el contenido."""
    c = Path(carpeta_sistema)
    archivos_m = {}
    for rel in base.archivos_del_sistema(c):
        try:
            archivos_m[rel] = (c / rel).stat().st_mtime_ns
        except OSError:
            continue
    try:
        raiz_mtime = c.stat().st_mtime_ns
    except OSError:
        raiz_mtime = 0
    return {"archivos": archivos_m, "raiz_mtime": raiz_mtime}


def reloj(pid: str, raiz: Path | None = None) -> dict:
    return reloj_en(carpeta(pid, raiz))


def abrir_archivo(pid: str, rel: str, raiz: Path | None = None) -> dict:
    """Lo que el editor necesita para abrir un archivo: su texto, o si es binario, una vista de solo lectura
    (tamaño y, para imágenes no muy grandes, los datos en base64). Ningún tipo de archivo se queda sin abrir."""
    return abrir_en(carpeta(pid, raiz), rel)


def guardar_archivo(pid: str, rel: str, contenido: str, raiz: Path | None = None) -> list[str]:
    """Guarda un archivo del catálogo y devuelve los errores de validación del sistema tras el cambio."""
    destino = _ruta_segura(pid, rel, raiz)
    if not rel.isascii() or " " in rel:
        raise ValueError("nombre de archivo: ASCII y sin espacios")
    if destino.name == base.MANIFIESTO:
        errores = base.validar_manifiesto(json.loads(contenido))
        if errores:
            return [f"no guardado: {e}" for e in errores]
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(contenido, encoding="utf-8")
    if destino.name == base.MANIFIESTO and destino.parent == carpeta(pid, raiz).resolve():
        entrada.actualizar(carpeta(pid, raiz))
    return esp.validar_sistema(carpeta(pid, raiz))


def borrar_archivo(pid: str, rel: str, raiz: Path | None = None) -> None:
    destino = _ruta_segura(pid, rel, raiz)
    if _protegido(pid, destino, raiz):
        raise ValueError(f"{destino.name} es obligatorio")
    destino.unlink()


def _protegido(pid: str, destino: Path, raiz: Path | None) -> bool:
    return destino.name in (base.MANIFIESTO, *esp.OBLIGATORIOS) and destino.parent == carpeta(pid, raiz).resolve()


def renombrar_archivo(pid: str, de: str, a: str, raiz: Path | None = None) -> list[str]:
    """Renombra o mueve un archivo, o una carpeta entera (todo lo que cuelga de `de/`), dentro del sistema. No pisa
    nada que ya exista y no mueve los obligatorios. Devuelve las rutas nuevas."""
    de, a = str(de).strip().strip("/"), str(a).strip().strip("/")
    if not de or not a or de == a:
        raise ValueError("indica la ruta actual y la nueva")
    if not a.isascii() or " " in a:
        raise ValueError("nombre de archivo: ASCII y sin espacios")
    origen = _ruta_segura(pid, de, raiz)
    _ruta_segura(pid, a, raiz)
    todos = archivos(pid, raiz)
    if origen.is_file():
        pares = [(de, a)]
    else:
        pares = [(r, a + r[len(de):]) for r in todos if r.startswith(de + "/")]
        if not pares:
            raise FileNotFoundError(f"no existe {de} en el sistema")
    for viejo, nuevo in pares:
        if _protegido(pid, _ruta_segura(pid, viejo, raiz), raiz):
            raise ValueError(f"{viejo} es obligatorio: no se mueve ni se renombra")
        if nuevo in todos or _ruta_segura(pid, nuevo, raiz).exists():
            raise FileExistsError(f"ya existe {nuevo}")
    for viejo, nuevo in pares:
        destino = _ruta_segura(pid, nuevo, raiz)
        destino.parent.mkdir(parents=True, exist_ok=True)
        _ruta_segura(pid, viejo, raiz).rename(destino)
    c = carpeta(pid, raiz).resolve()
    for padre in sorted({_ruta_segura(pid, v, raiz).parent for v, _ in pares}, key=lambda x: len(x.parts), reverse=True):
        d = padre
        while d != c and d.is_dir() and not any(d.iterdir()):
            d.rmdir()
            d = d.parent
    return [n for _, n in pares]


def borrar_carpeta_de_sistema(pid: str, rel: str, raiz: Path | None = None) -> list[str]:
    """Borra todos los archivos de una carpeta del sistema (salvo que haya obligatorios). Devuelve los borrados."""
    rel = str(rel).strip().strip("/")
    _ruta_segura(pid, rel, raiz)
    dentro = [r for r in archivos(pid, raiz) if r.startswith(rel + "/")]
    if not dentro:
        raise FileNotFoundError(f"no existe la carpeta {rel} en el sistema")
    for r in dentro:
        if _protegido(pid, _ruta_segura(pid, r, raiz), raiz):
            raise ValueError(f"{r} es obligatorio")
    for r in dentro:
        _ruta_segura(pid, r, raiz).unlink()
    d = _ruta_segura(pid, rel, raiz)
    if d.is_dir():
        shutil.rmtree(d, ignore_errors=True)
    return dentro


def anotar_version(c: Path, version: str, nota: str = "") -> bool:
    """Añade la entrada «## version» al CHANGELOG.md del sistema (si tiene esa pieza y aún no la tiene), encima de las
    anteriores. True si lo cambió."""
    ruta = c / "CHANGELOG.md"
    if not ruta.is_file():
        return False
    texto = ruta.read_text(encoding="utf-8")
    if any(linea.strip() == f"## {version}" for linea in texto.splitlines()):
        return False
    entrada = f"## {version}\n\n- {(nota or '').strip() or NOTA_POR_DEFECTO}\n\n"
    i = texto.find("\n## ")
    nuevo = texto[:i + 1] + entrada + texto[i + 1:] if i >= 0 else texto.rstrip("\n") + "\n\n" + entrada.rstrip("\n") + "\n"
    ruta.write_text(nuevo, encoding="utf-8")
    return True


def versionar(pid: str, nivel: str, raiz: Path | None = None, nota: str = "") -> str:
    """Sube la versión del sistema y deja su entrada en CHANGELOG.md (con `nota` o una línea para completar)."""
    if nivel not in NIVELES:
        raise ValueError(f"nivel: {', '.join(NIVELES)}")
    c = carpeta(pid, raiz)
    m = base.leer_manifiesto(c)
    mayor, menor, parche = esp.version_tupla(m["version"])
    nueva = {"mayor": (mayor + 1, 0, 0), "menor": (mayor, menor + 1, 0), "parche": (mayor, menor, parche + 1)}[nivel]
    m["version"] = ".".join(map(str, nueva))
    (c / base.MANIFIESTO).write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    anotar_version(c, m["version"], nota)
    return m["version"]


def sincronizar_comun(raiz: Path | None = None) -> list[str]:
    """Copia `sistemas-de-gobernanza/_base/scripts/uxyn/` en cada sistema del catálogo (copias locales que git no versiona: sirven
    para ejecutar sus scripts y pruebas desde la fuente). Devuelve los ids en los que cambió algo."""
    cambiados = []
    for pid, (c, _) in _sistemas(raiz).items():
        destino = c / esp.DESTINO_COMUN
        antes = {p.name: base.sha256(p) for p in destino.glob("*.py")} if destino.is_dir() else {}
        despues = {p.name: base.sha256(p) for p in esp.COMUN.glob("*.py")}
        if antes != despues:
            if destino.exists():
                shutil.rmtree(destino)
            shutil.copytree(esp.COMUN, destino, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            cambiados.append(pid)
    return cambiados


def construir(pid: str, destino: Path, raiz: Path | None = None) -> Path:
    """Construye el sistema en `destino/<id>/` (reemplaza si existe) con `scripts/uxyn/` de `sistemas-de-gobernanza/_base/` y lo valida
    como construido."""
    fuente = carpeta(pid, raiz)
    errores = esp.validar_sistema(fuente)
    if errores:
        raise ValueError(f"{pid}: el catálogo no valida: {'; '.join(errores)}")
    salida = Path(destino) / pid
    if salida.exists():
        shutil.rmtree(salida)
    def ignorar(carpeta: str, nombres: list[str]) -> set[str]:
        fuera = set(shutil.ignore_patterns("__pycache__", "*.pyc")(carpeta, nombres))
        if Path(carpeta).resolve() == (fuente / base.SCRIPTS).resolve():
            # Siempre la de _base; ignora copia local (nombre nuevo y el anterior).
            fuera.update({"uxyn", "comun"})
        return fuera
    shutil.copytree(fuente, salida, ignore=ignorar)
    destino_scripts = salida / esp.DESTINO_COMUN
    if destino_scripts.exists():
        shutil.rmtree(destino_scripts)
    shutil.copytree(esp.COMUN, destino_scripts, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (salida / base.INTEGRIDAD).write_text(json.dumps(base.calcular_integridad(salida), ensure_ascii=False, indent=2) + "\n",
                                          encoding="utf-8")
    errores = esp.validar_sistema(salida, construido=True)
    if errores:
        raise ValueError(f"{pid}: la construcción no valida: {'; '.join(errores)}")
    return salida

