"""Repair the local uxyngraphar home installation and optionally registered projects."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import kit_home as home_mod
import tool as tool_mod
import projects as projects_mod
import repo

from .kit_home import ar
import core
nucleo = core


def _launcher_python(path: str) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            first = fh.readline().strip()
    except OSError:
        return ""
    return first[2:].split()[0] if first.startswith("#!") and first[2:].strip() else ""


def repair_home(download: bool = True) -> dict:
    home = str(home_mod.carpeta())
    done: list[str] = []
    issues: list[str] = []
    os.makedirs(home, exist_ok=True)
    with ar.Candado(home):
        if ar.apartar_legado(home):
            done.append("versiones del legado apartadas en legado/")
        ar.limpiar_restos(home)
        import panel

        if (home_mod.carpeta() / panel.ESTADO).is_file() and not panel.panel_abierto():
            (home_mod.carpeta() / panel.ESTADO).unlink(missing_ok=True)
            done.append("panel.json hu\u00e9rfano retirado")
        for ver in ar.versiones_guardadas(home):
            bad = ar.archivos_alterados(os.path.join(home, "versiones", ver))
            if not bad:
                continue
            if not download:
                issues.append(f"versi\u00f3n {ver}: {len(bad)} archivos da\u00f1ados ({', '.join(bad[:3])}\u2026)")
                continue
            try:
                ar.instalar_version(home, ver, forzar=True)
                done.append(f"versi\u00f3n {ver}: {len(bad)} archivos da\u00f1ados; descargada y comprobada de nuevo")
            except ar.ErrorInstalacion as exc:
                issues.append(f"versi\u00f3n {ver}: da\u00f1ada y no se pudo descargar de nuevo ({exc})")
        record = ar.leer_registro(home)
        active = ar.version_activa(home)
        if not active and not ar.versiones_guardadas(home) and not record.get("lanzadores"):
            return {
                "hechos": done, "problemas": issues, "activa": "",
                "nota": f"no hay ninguna herramienta instalada en {home} (esta es la copia del repositorio)",
            }
        if active and download and ar.VERSION_RE.match(active) and not ar.version_completa(os.path.join(home, "versiones", active)):
            try:
                ar.instalar_version(home, active, forzar=True)
                done.append(f"versi\u00f3n activa {active}: estaba incompleta; descargada y comprobada de nuevo")
            except ar.ErrorInstalacion as exc:
                done.append(f"versi\u00f3n activa {active}: incompleta y no se pudo descargar de nuevo ({exc}); busco otra")
        if not ar.version_completa(os.path.join(home, "versiones", active or "-")):
            saved = ar.versiones_guardadas(home)
            candidates = [v for v in [record.get("ultima_buena"), record.get("anterior")] if v in saved] + saved[::-1]
            for ver in candidates:
                try:
                    record = ar.activar_version(home, ver)
                    done.append(f"la versi\u00f3n activa ({active or 'ninguna'}) no estaba completa; activa ahora la {ver}")
                    active = ver
                    break
                except ar.ErrorInstalacion as exc:
                    issues.append(f"no pude activar la {ver}: {exc}")
            else:
                issues.append("no hay ninguna versi\u00f3n completa: ejecuta el instalador de una l\u00ednea con --reparar")
        else:
            code, output = ar.ejecutar_motor(os.path.join(home, "versiones", active), home, "_casa", "migrar")
            if code != 0:
                issues.append(f"datos de la casa: {output.strip()}")
        if tool_mod.instalada() or ar.versiones_guardadas(home):
            before = {r: _launcher_python(r) for r in record.get("lanzadores", []) if os.path.isfile(r)}
            launcher, files = ar.crear_lanzadores(home, record)
            record["lanzadores"] = sorted(set([r for r in record.get("lanzadores", []) if os.path.isfile(r)] + files))
            if launcher not in before:
                done.append(f"comando rehecho: {launcher}")
            for path, py_exe in before.items():
                if py_exe and py_exe != "/usr/bin/env" and not os.path.isfile(py_exe):
                    done.append(f"{path}: usaba un Python que ya no existe ({py_exe}); ahora usa {sys.executable}")
            profile = record.get("perfil")
            if profile and os.path.isfile(profile):
                with open(profile, encoding="utf-8", errors="replace") as fh:
                    if ar.BLOQUE_INI not in fh.read():
                        ar.agregar_a_perfil(ar.carpeta_bin(home))
                        done.append(f"PATH: bloque repuesto en {profile}")
            types = sorted({a.get("tipo") for a in record.get("accesos", []) if a.get("tipo")})
            broken = [a for a in record.get("accesos", []) if a.get("ruta") and not os.path.lexists(a["ruta"])]
            if broken and types:
                ar.quitar_accesos(record)
                warnings = ar.crear_accesos(home, launcher, types, record)
                done.append(f"accesos directos rehechos: {', '.join(types)}")
                issues += warnings
            ar.escribir_registro(home, record)
            if active:
                try:
                    ar._probar_lanzador(launcher, active)
                except ar.ErrorInstalacion as exc:
                    issues.append(str(exc))
    return {"hechos": done, "problemas": issues, "activa": ar.version_activa(home)}


def repair_projects() -> list[dict]:
    import core

    out = []
    for path in projects_mod.listar():
        row = {"ruta": path, "nombre": Path(path).name, "hechos": [], "error": ""}
        try:
            if not Path(path).is_dir():
                raise FileNotFoundError("la carpeta ya no existe")
            row["hechos"] = repo.reparar(Path(path))
            receipts = nucleo.asegurar_recibos(Path(path), origen="reparar")
            if receipts:
                row["hechos"].append(f"recibos: {', '.join(receipts)}")
        except (ValueError, OSError, repo.transaccion.ProyectoOcupado) as exc:
            row["error"] = str(exc)
        out.append(row)
    return out


def repair(include_projects: bool = False, download: bool = True) -> dict:
    report = repair_home(download)
    if include_projects:
        report["proyectos"] = repair_projects()
    return report


# 1.x compatibility aliases
casa, herramienta, proyectos = home_mod, tool_mod, projects_mod
_python_del_lanzador, reparar_proyectos = _launcher_python, repair_projects


def reparar_casa(descargar: bool = True) -> dict:
    return repair_home(download=descargar)


def reparar(con_proyectos: bool = False, descargar: bool = True) -> dict:
    return repair(include_projects=con_proyectos, download=descargar)
