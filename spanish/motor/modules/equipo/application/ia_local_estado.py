"""IA del Creador local (ADR 0013 y 0014): modelos de este equipo, tus suscripciones o la clave de tu cuenta.

- Locales: solo `http://127.0.0.1` / `localhost`. Nada sale del equipo y no hace falta clave.
- Suscripciones en este equipo (ADR 0014): el kit le pide la respuesta a la CLI oficial del proveedor (Claude Code,
  Codex, Copilot CLI, Qwen Code, Cursor CLI, Kimi Code CLI, OpenCode) con la sesión que ya tienes en ella. El kit nunca lee ni copia sus tokens: la
  suscripción no sale de tu ordenador. Cada una lleva su aviso honesto de términos (`SUSCRIPCIONES`).
  Gemini CLI se ofrece con riesgo alto: los términos de Google prohíben usarlo desde software de terceros.
- «servidor»: el kit pide `POST /me/ia/completar` con la sesión del equipo; el servidor usa tu clave o suscripción
  por defecto (cifrada allí, nunca llega a este equipo) y anota el uso en «IA y conexiones».

Las respuestas son texto: quien llama (panel) decide qué hacer con él; nunca se escribe nada sin que la persona acepte.
"""

from __future__ import annotations

from .ia_local_base import IaNoDisponible, _BLOQUEO_LOGIN, _SESIONES_LOGIN, _snapshot_login  # noqa: E402
from .ia_local_sesion import _terminar_proceso  # noqa: E402
from .ia_local_proveedores import (  # noqa: E402
    AYUDA_SIN_IA,
    INCLUIDAS,
    LOCALES,
    MAX_ARGUMENTO,
    NO_PERMITIDAS,
    PROVEEDORES,
    SEGUNDOS_CLI,
    SUSCRIPCIONES,
    SUSCRIPCIONES_WEB,
    _SIN_IA,
    _cli,
    _pedir,
    _plano,
    _url_local,
)

INSTRUCCIONES_MEJORAR = (
    "Eres el asistente del Creador de uxyngraphar. Mejoras un archivo de un sistema de gobernanza (protocolo del kit). "
    "Devuelve SOLO el contenido completo del archivo mejorado, sin explicaciones ni bloques ```. Conserva el formato "
    "(Markdown o JSON válido), los identificadores, los marcadores de fichas y el frontmatter.")
INSTRUCCIONES_REVISAR = (
    "Eres revisor de sistemas de gobernanza de uxyngraphar. Lee los archivos y devuelve un informe breve en Markdown: "
    "«Problemas» (lo que impide usarlo bien) y «Sugerencias» (mejoras), cada punto con el archivo afectado.")
INSTRUCCIONES_FRAGMENTO = (
    "Eres el asistente del Creador de uxyngraphar. Mejoras UN fragmento de un archivo de un sistema de gobernanza para "
    "agentes de IA: más claro, concreto y comprobable. Devuelve SOLO el texto que sustituye al fragmento, sin "
    "explicaciones, comillas ni bloques ```. Conserva el idioma, el formato Markdown o JSON del fragmento y su extensión "
    "aproximada; no repitas el resto del archivo.")

SEGUNDOS_SONDEO = 1.5
SEGUNDOS_RESPUESTA = 180
MAX_CARACTERES = 200_000


def estado_sesion_cli(sesion_id: str) -> dict:
    """Estado actual de un inicio de sesión lanzado desde el panel."""
    with _BLOQUEO_LOGIN:
        sesion = _SESIONES_LOGIN.get(sesion_id)
        if not sesion:
            raise ValueError("sesión de inicio no encontrada")
        return _snapshot_login(sesion)


def cancelar_sesion_cli(sesion_id: str) -> dict:
    """Detiene un inicio de sesión en curso."""
    with _BLOQUEO_LOGIN:
        sesion = _SESIONES_LOGIN.get(sesion_id)
        if not sesion:
            raise ValueError("sesión de inicio no encontrada")
        if sesion["estado"] == "en_curso":
            sesion["estado"] = "cancelado"
            proc = sesion["proc"]
        else:
            proc = None
        snap = _snapshot_login(sesion)
    _terminar_proceso(proc)
    return snap


def _mensajes(sistema: str, mensajes: list[dict]) -> list[dict]:
    limpios = [{"role": m["role"], "content": str(m["content"])} for m in mensajes
               if isinstance(m, dict) and m.get("role") in ("user", "assistant") and m.get("content")]
    if not limpios:
        raise ValueError("falta el mensaje")
    if sum(len(m["content"]) for m in limpios) + len(sistema) > MAX_CARACTERES:
        raise ValueError("la conversación es demasiado larga")
    return ([{"role": "system", "content": sistema}] if sistema else []) + limpios


def completar(proveedor: str, mensajes: list[dict], sistema: str = "", modelo: str = "") -> dict:
    """Respuesta completa del modelo: {texto, modelo, proveedor}."""
    from . import ia_local as publico
    if publico.completar is not completar:
        return publico.completar(proveedor, mensajes, sistema, modelo)
    if proveedor == "servidor":
        raise IaNoDisponible(
            "La vía «servidor» (claves de la cuenta) ya no está en el kit (1.7.0). "
            "Usa Ollama, LM Studio o una CLI oficial, o completa con IA en la web."
        )
    if proveedor not in PROVEEDORES:
        raise ValueError(f"proveedor: uno de {', '.join(PROVEEDORES)}")
    todos = _mensajes(sistema, mensajes)
    if proveedor in SUSCRIPCIONES:
        return {"texto": _cli(proveedor, _plano(todos)), "modelo": SUSCRIPCIONES[proveedor]["nombre"],
                "proveedor": proveedor}
    if not modelo:
        raise ValueError("elige un modelo local")
    if proveedor == "ollama":
        r = _pedir(_url_local("ollama") + "/api/chat", {"model": modelo, "messages": todos, "stream": False},
                   SEGUNDOS_RESPUESTA)
        texto = (r.get("message") or {}).get("content", "")
    else:
        r = _pedir(_url_local("lmstudio") + "/v1/chat/completions", {"model": modelo, "messages": todos, "stream": False},
                   SEGUNDOS_RESPUESTA)
        texto = ((r.get("choices") or [{}])[0].get("message") or {}).get("content", "")
    if not isinstance(texto, str) or not texto.strip():
        raise IaNoDisponible(f"{proveedor}: respuesta vacía")
    return {"texto": texto, "modelo": modelo, "proveedor": proveedor}


def sin_cercas(texto: str) -> str:
    """Quita una cerca ``` envolvente si el modelo la añadió pese a las instrucciones."""
    t = texto.strip()
    if t.startswith("```") and t.endswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else ""
        t = t.rsplit("```", 1)[0]
    return t.rstrip() + "\n"


def mejorar(proveedor: str, modelo: str, ruta: str, contenido: str, instruccion: str) -> dict:
    pedido = f"Archivo: {ruta}\nQué mejorar: {instruccion or 'claridad, precisión y completitud'}\n\n---\n{contenido}"
    r = completar(proveedor, [{"role": "user", "content": pedido}], INSTRUCCIONES_MEJORAR, modelo)
    return {**r, "propuesta": sin_cercas(r["texto"])}


def mejorar_fragmento(proveedor: str, modelo: str, ruta: str, contenido: str, fragmento: str, instruccion: str) -> dict:
    """Reescribe solo `fragmento` (con el archivo como contexto). Devuelve {texto, modelo, proveedor, propuesta}."""
    if not fragmento.strip():
        raise ValueError("fragmento: selecciona el texto que quieres mejorar")
    pedido = (f"Archivo: {ruta}\nQué mejorar: {instruccion or 'claridad, precisión y lo que falte'}\n\n"
              f"=== Archivo completo (contexto) ===\n{contenido[:MAX_CARACTERES // 2]}\n\n"
              f"=== Fragmento que debes reescribir ===\n{fragmento}")
    r = completar(proveedor, [{"role": "user", "content": pedido}], INSTRUCCIONES_FRAGMENTO, modelo)
    propuesta = sin_cercas(r["texto"])
    # Conserva los saltos de línea del borde del fragmento original (la IA suele recortarlos).
    if not fragmento.endswith("\n"):
        propuesta = propuesta.rstrip("\n")
    return {**r, "propuesta": propuesta}


def revisar(proveedor: str, modelo: str, archivos: dict[str, str]) -> dict:
    cuerpo = "\n\n".join(f"=== {rel} ===\n{t}" for rel, t in sorted(archivos.items()))[:MAX_CARACTERES - 4000]
    return completar(proveedor, [{"role": "user", "content": cuerpo}], INSTRUCCIONES_REVISAR, modelo)