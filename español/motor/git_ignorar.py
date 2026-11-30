"""Interruptor «subir uxyngraphar a git» de cada proyecto.

Encendido (ignorar) añade al `.gitignore` del proyecto un bloque marcado que deja fuera la carpeta de uxyngraphar;
apagado lo quita y la carpeta vuelve a subirse con el resto del proyecto. Solo se toca ese bloque: el resto del
`.gitignore` es de la persona y se conserva tal cual (también sus saltos de línea). Repetir la acción no cambia nada.

Ignorar no quita del repositorio lo que git ya seguía: con `dejar_de_seguir` se hace `git rm -r --cached` de la carpeta
(sale del índice; en el disco no se borra nada) y el siguiente commit deja de incluirla.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import generar

ARCHIVO = ".gitignore"
INICIO = "# >>> uxyngraphar (no subir a git: lo gestiona «uxyngraphar git»)"
FIN = "# <<< uxyngraphar"


def _carpeta() -> str:
    return generar.base.CARPETA_RAIZ


def _bloque(salto: str) -> str:
    return salto.join([INICIO, f"/{_carpeta()}/", FIN]) + salto


def _partir(texto: str) -> tuple[str, bool, str]:
    """(texto sin el bloque, había bloque, salto de línea del archivo)."""
    salto = "\r\n" if "\r\n" in texto else "\n"
    lineas = texto.splitlines(keepends=True)
    fuera: list[str] = []
    dentro = hubo = False
    for linea in lineas:
        limpia = linea.strip()
        if not dentro and limpia == INICIO:
            dentro = hubo = True
            continue
        if dentro:
            if limpia == FIN:
                dentro = False
            continue
        fuera.append(linea)
    if dentro:   # bloque sin cierre: no se adivina dónde acaba; se deja el archivo como estaba
        return texto, False, salto
    return "".join(fuera), hubo, salto


def _es_git(raiz: Path) -> bool:
    return (raiz / ".git").exists()


def _seguidos(raiz: Path) -> int | None:
    """Cuántos archivos de la carpeta de uxyngraphar sigue git (None si no hay git o no se puede saber)."""
    if not _es_git(raiz) or not shutil.which("git"):
        return None
    try:
        r = subprocess.run(["git", "ls-files", "--", _carpeta()], cwd=raiz, capture_output=True, text=True,  # noqa: S607
                           timeout=20, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return len([x for x in r.stdout.splitlines() if x.strip()]) if r.returncode == 0 else None


def estado(raiz: Path) -> dict:
    """{"ignorado", "git", "archivo", "carpeta", "seguidos"}: lo que el panel y la CLI enseñan del interruptor."""
    raiz = Path(raiz)
    ruta = raiz / ARCHIVO
    texto = ruta.read_bytes().decode("utf-8", errors="replace") if ruta.is_file() else ""
    _, hubo, _ = _partir(texto)
    return {"ignorado": hubo, "git": _es_git(raiz), "archivo": ARCHIVO, "carpeta": _carpeta(),
            "seguidos": _seguidos(raiz) if hubo else None}


def cambiar(raiz: Path, ignorar: bool, dejar_de_seguir: bool = False) -> dict:
    """Pone (ignorar=True) o quita el bloque. Idempotente. Devuelve el estado nuevo y «cambiado»."""
    raiz = Path(raiz)
    if not raiz.is_dir():
        raise ValueError(f"{raiz}: no es una carpeta")
    ruta = raiz / ARCHIVO
    original = ruta.read_bytes().decode("utf-8") if ruta.is_file() else ""
    resto, hubo, salto = _partir(original)
    if not hubo and INICIO in original:
        raise ValueError(f"{ruta}: el bloque de uxyngraphar está incompleto (falta «{FIN}»); arréglalo a mano")
    if ignorar:
        nuevo = original if hubo else original + (salto if original and not original.endswith(("\n", "\r")) else "") + _bloque(salto)
    else:
        nuevo = resto
    cambiado = nuevo != original
    if cambiado:
        if nuevo:
            ruta.write_text(nuevo, encoding="utf-8", newline="")
        else:   # el archivo solo tenía nuestro bloque: se deja como antes, sin .gitignore
            ruta.unlink(missing_ok=True)
    dejados = 0
    if ignorar and dejar_de_seguir:
        dejados = _dejar_de_seguir(raiz)
    return {**estado(raiz), "cambiado": cambiado, "dejados_de_seguir": dejados}


def _dejar_de_seguir(raiz: Path) -> int:
    n = _seguidos(raiz) or 0
    if not n:
        return 0
    r = subprocess.run(["git", "rm", "-r", "--cached", "--quiet", "--", _carpeta()], cwd=raiz,  # noqa: S607
                       capture_output=True, text=True, timeout=60, check=False)
    if r.returncode != 0:
        raise ValueError(f"git no pudo dejar de seguir {_carpeta()}/: {(r.stderr or r.stdout).strip()[:300]}")
    return n
