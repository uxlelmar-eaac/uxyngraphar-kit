"""Cambios en un proyecto como una transacción: antes de instalar, actualizar, quitar o retirar sistemas se respalda todo
lo que el motor toca en el repo (fuera del repo, en `respaldos/proyectos/` de la carpeta de uxyngraphar) y, si algo
falla a mitad, se restaura tal cual. Un respaldo con `"en_curso": true` es una transacción interrumpida (corte de luz,
proceso matado): `reparar` la restaura.

Un candado por proyecto (`.bloqueo` junto a sus respaldos, creado con O_EXCL) impide que dos procesos (el panel y la
CLI, o dos CLIs) cambien el mismo proyecto a la vez: si uno fallara, su restauración borraría lo que hizo el otro. Un
candado cuyo proceso ya no vive se considera abandonado y se retira."""
from __future__ import annotations
import hashlib
import json
import os
import shutil
import stat
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path
import casa
import especificacion as esp
base = esp.base
GUARDADOS = 3
MANIFIESTO = "transaccion.json"
CANDADO = ".bloqueo"
class ProyectoOcupado(RuntimeError):
    """Otro proceso está cambiando este proyecto ahora mismo."""
def elementos() -> list[str]:
    """Rutas (relativas a la raíz de la app) que el motor puede cambiar en un proyecto."""
    import protecciones
    return [base.CARPETA_SISTEMAS_DE_GOBERNANZA, f"{base.CARPETA_RAIZ}/{esp.INDICE}", f"{base.CARPETA_RAIZ}/{esp.FLUJO}",
            "AGENTES.md", "AGENTS.md", "CLAUDE.md", ".github/copilot-instructions.md", protecciones.CLAUDE,
            *protecciones.EXCLUSIONES]
def _forzar_escritura(funcion, ruta, _exc):
    os.chmod(ruta, stat.S_IWRITE | stat.S_IREAD | stat.S_IEXEC)
    funcion(ruta)
def borrar(ruta: Path) -> None:
    ruta = Path(ruta)
    if ruta.is_symlink() or ruta.is_file():
        try:
            ruta.unlink()
        except PermissionError:
            os.chmod(ruta, stat.S_IWRITE | stat.S_IREAD)
            ruta.unlink()
    elif ruta.is_dir():
        if sys.version_info >= (3, 12):
            shutil.rmtree(ruta, onexc=_forzar_escritura)
        else:
            shutil.rmtree(ruta, onerror=_forzar_escritura)
def carpeta_respaldos(raiz_app: Path) -> Path:
    raiz_app = Path(raiz_app).resolve()
    clave = hashlib.sha256(str(raiz_app).encode("utf-8")).hexdigest()[:12]
    return casa.carpeta() / "respaldos" / "proyectos" / f"{raiz_app.name}-{clave}"
def _enlazar(origen: str, destino: str) -> None:
    """Enlace duro si el sistema de archivos lo permite; si no, copia. Solo para sistemas instalados: son de solo
    lectura y el motor los sustituye por renombrado, nunca escribiendo encima, así que el respaldo conserva su contenido."""
    try:
        os.link(origen, destino)
    except OSError:
        shutil.copy2(origen, destino)
def _copiar(origen: Path, destino: Path, enlazar: bool = False) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    if origen.is_dir():
        shutil.copytree(origen, destino, ignore=shutil.ignore_patterns(".construyendo-*", ".*.anterior", "__pycache__"),
                        copy_function=_enlazar if enlazar else shutil.copy2)
    else:
        shutil.copy2(origen, destino)
FLUJO_BUENO = "FLUJO-bueno.json"
def guardar_flujo_bueno(raiz_app: Path) -> None:
    """Copia, junto a los respaldos, el FLUJO.json que dejó un cambio terminado bien: «reparar» lo recupera si luego
    se estropea, aunque el respaldo de ese cambio se haya borrado por no cambiar nada."""
    raiz_app = Path(raiz_app).resolve()
    ruta = raiz_app / base.CARPETA_RAIZ / esp.FLUJO
    import generar
    try:
        texto = ruta.read_text(encoding="utf-8") if ruta.is_file() and not ruta.is_symlink() else ""
        valido = bool(texto) and not esp.validar_flujo(json.loads(texto), {m["id"] for m in generar.instalados(raiz_app)})
    except (OSError, ValueError):
        return
    if valido:
        destino = carpeta_respaldos(raiz_app) / FLUJO_BUENO
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8")
def huella(raiz_app: Path, sistemas: list[str] | None = None) -> str:
    """Huella de lo que el motor puede tocar en el proyecto (las mismas rutas que guarda `respaldar`): si no cambia, el
    cambio no hizo nada y su respaldo sobra."""
    raiz_app = Path(raiz_app).resolve()
    h = hashlib.sha256()
    for rel in elementos():
        origen = raiz_app / rel
        raices = [origen / pid for pid in sistemas] if rel == base.CARPETA_SISTEMAS_DE_GOBERNANZA and sistemas is not None else [origen]
        for r in raices:
            if r.is_symlink() or not r.exists():
                h.update(f"{'L' if r.is_symlink() else '-'} {r.relative_to(raiz_app).as_posix()}\0".encode())
                continue
            for p in [r, *sorted(r.rglob("*"))] if r.is_dir() else [r]:
                h.update(p.relative_to(raiz_app).as_posix().encode("utf-8") + b"\0")
                if p.is_file() and not p.is_symlink():
                    h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()
def respaldar(raiz_app: Path, motivo: str, sistemas: list[str] | None = None) -> Path:
    """Copia fuera del repo lo que el motor puede tocar. Con `sistemas`, de `uxyngraphar/sistemas-de-gobernanza/` solo esos (los que la
    operación va a cambiar): el resto no se respalda ni se toca al restaurar (M-10)."""
    raiz_app = Path(raiz_app).resolve()
    carpeta = carpeta_respaldos(raiz_app) / time.strftime("%Y%m%d-%H%M%S")
    n = 1
    while carpeta.exists():
        n += 1
        carpeta = carpeta.with_name(f"{carpeta.name.split('~')[0]}~{n:03d}")
    presentes, parciales = [], []
    for rel in elementos():
        origen = raiz_app / rel
        if origen.is_symlink():
            continue
        if rel == base.CARPETA_SISTEMAS_DE_GOBERNANZA and sistemas is not None:
            for pid in sistemas:
                if (origen / pid).is_dir():
                    _copiar(origen / pid, carpeta / "copia" / rel / pid, enlazar=True)
                    parciales.append(pid)
            continue
        if origen.exists():
            _copiar(origen, carpeta / "copia" / rel, enlazar=rel == base.CARPETA_SISTEMAS_DE_GOBERNANZA)
            presentes.append(rel)
    carpeta.mkdir(parents=True, exist_ok=True)
    trabajo = raiz_app / base.CARPETA_TRABAJO
    previas = sorted(d.name for d in trabajo.iterdir() if d.is_dir()) if trabajo.is_dir() else []
    datos = {"raiz": str(raiz_app), "motivo": motivo, "presentes": presentes, "trabajo": previas,
             "trabajo_existia": trabajo.is_dir(), "en_curso": True,
             **({"sistemas_parcial": list(sistemas), "sistemas_presentes": parciales} if sistemas is not None else {}),
             "fecha": time.strftime("%Y-%m-%dT%H:%M:%S")}
    (carpeta / MANIFIESTO).write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return carpeta
_hilo = threading.local()   # por hilo: el panel atiende cada pedido en su propio hilo

from .transaccion_restaurar import restaurar, _cerrar, _orden, respaldos, guardados, _podar, listar, deshacer, interrumpida, ultimo, _de_este_hilo, _abandonado, ocupado, candado, transaccion  # noqa: E402

