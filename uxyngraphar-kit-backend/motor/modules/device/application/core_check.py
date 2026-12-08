"""Immutable core integrity checks: installed systems, external receipts, and alerts."""
from __future__ import annotations

from pathlib import Path

import specification as spec
import generate
import protections

from .core import _editor_de, _sha_indice, _sha_integridad, leer_recibo, registrar_alerta

base = spec.base


def _check_system(root: Path, folder: Path, *, network: bool = False) -> dict:
    """Build integrity report for one installed governance system."""
    integrity_report = base.comprobar_integridad(folder)
    files_ok = base.integro(integrity_report)
    try:
        manifest = base.leer_manifiesto(folder)
    except (OSError, ValueError, KeyError) as exc:
        return {
            "id": folder.name, "ok": False, "integro": False, "sin_recibo": True,
            "recibo_roto": False, "indice_desalineado": False,
            "integridad": integrity_report, "errores": [f"manifiesto: {exc}"], "avisos": [],
        }
    editor = _editor_de(manifest)
    version = str(manifest.get("version") or "")
    system_id = manifest.get("id") or folder.name
    sha_int = _sha_integridad(folder)
    receipt = leer_recibo(root, editor, system_id, version)
    no_receipt = receipt is None
    broken_receipt = False
    index_mismatch = False
    errors: list[str] = list(integrity_report.get("errores") or [])
    warnings: list[str] = []

    if not files_ok:
        errors.append("archivos no coinciden con integridad.uxyn.json")
    if no_receipt:
        warnings.append("sin recibo externo (se generar\u00e1 al reparar/actualizar o con asegurar_recibos)")
    elif sha_int and receipt.get("sha256_integridad") != sha_int:
        broken_receipt = True
        errors.append("recibo: sha256 de integridad.uxyn.json no coincide (posible reescritura a juego)")
    if network and receipt and isinstance(receipt.get("sha256"), str) and receipt["sha256"]:
        from_index = _sha_indice(editor, system_id, version)
        if from_index and from_index != receipt["sha256"]:
            index_mismatch = True
            warnings.append("sha256 del recibo no coincide con el \u00edndice del servidor")
    return {
        "id": system_id, "editor": editor, "version": version,
        "ok": files_ok and not broken_receipt,
        "integro": files_ok and not broken_receipt,
        "sin_recibo": no_receipt, "recibo_roto": broken_receipt,
        "indice_desalineado": index_mismatch, "integridad": integrity_report,
        "errores": errors, "avisos": warnings,
    }


def _looks_like_kit_home(marker: Path) -> bool:
    """True if `marker` is the machine kit home (not a project's `.uxyngraphar/`)."""
    try:
        import kit_home

        if marker.resolve() == kit_home.carpeta().resolve():
            return True
    except (OSError, ValueError, ImportError):
        pass
    return any((marker / name).exists() for name in ("versiones", "actual", "casa.json", "instalacion.json"))


def _misaligned_protections(root: Path) -> str | None:
    """Compare expected deny rules; skip user home / kit home (not projects)."""
    try:
        root = Path(root).resolve()
        marker = root / base.CARPETA_RAIZ
        if not marker.is_dir() or _looks_like_kit_home(marker):
            return None
        if root == Path.home().resolve():
            return None
        installed = generate.instalados(root)
        claude_path = root / protections.CLAUDE
        cfg = protections.leer_ajustes_claude(claude_path) if claude_path.is_file() else {}
        deny = set(cfg.get("permissions", {}).get("deny", []))
        missing = [r for r in protections.reglas_deny(installed) if r not in deny]
        if missing:
            return f"faltan {len(missing)} reglas deny"
    except (ValueError, OSError) as exc:
        return str(exc)
    return None


def check(root: Path, system_id: str | None = None, *, network: bool = False, alert: bool = True) -> dict:
    """Check system integrity, receipts, flow tamper, and Claude protections."""
    root = Path(root).resolve()
    systems_dir = root / base.CARPETA_SISTEMAS_DE_GOBERNANZA
    ids = [system_id] if system_id else ([m["id"] for m in generate.instalados(root)] if systems_dir.is_dir() else [])
    systems = []
    for sid in ids:
        folder = systems_dir / sid
        if not folder.is_dir():
            systems.append({
                "id": sid, "ok": False, "integro": False, "sin_recibo": True, "recibo_roto": False,
                "indice_desalineado": False, "integridad": {}, "errores": ["no instalado"], "avisos": [],
            })
            continue
        systems.append(_check_system(root, folder, network=network))
    flow_changed = bool(base.flujo_cambiado_fuera(root))
    prot = _misaligned_protections(root)
    if alert:
        for item in systems:
            if item.get("recibo_roto") or (not item.get("integro") and item.get("errores")):
                registrar_alerta(
                    "integridad",
                    f"SISTEMA ALTERADO: {item['id']}. Reinstala desde el panel o `uxyngraphar actualizar`.",
                    proyecto=str(root), sistema=item["id"], detalle=item.get("errores") or [],
                )
        if flow_changed:
            registrar_alerta("flujo", f"flujo.uxyn.json de {root.name} cambi\u00f3 fuera del motor.", proyecto=str(root))
        if prot:
            registrar_alerta("protecciones", f"{root.name}: protecciones {prot}", proyecto=str(root))
    ok = all(s.get("integro") for s in systems) and not any(s.get("recibo_roto") for s in systems)
    return {
        "proyecto": str(root), "ok": ok, "sistemas": systems,
        "flujo_cambiado": flow_changed, "protecciones": prot or "al d\u00eda",
    }


def altered_system_message(system_id: str) -> str:
    return (
        f"SISTEMA ALTERADO: \u00ab{system_id}\u00bb. Detente y avisa a la persona; no lo repares t\u00fa. "
        "Reinstala desde el panel o con `uxyngraphar actualizar` / `uxyngraphar reparar --proyectos`."
    )


# 1.x compatibility aliases
esp, generar, protecciones = spec, generate, protections
_protecciones_desalineadas, mensaje_sistema_alterado = _misaligned_protections, altered_system_message


def _comprobar_sistema(raiz: Path, carpeta: Path, *, red: bool = False) -> dict:
    return _check_system(raiz, carpeta, network=red)


def comprobar(raiz: Path, id: str | None = None, *, red: bool = False, alertar: bool = True) -> dict:
    return check(raiz, id, network=red, alert=alertar)
