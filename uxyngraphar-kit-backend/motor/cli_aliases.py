"""Canonical English CLI commands, flags, sub-actions and choices with Spanish 1.x aliases."""

from __future__ import annotations

TOOL_EN_TO_ES: dict[str, str] = {
    "self-update": "autoactualizar",
    "use": "usar",
    "repair": "reparar",
    "uninstall": "desinstalar",
    "help": "ayuda",
    "version": "version",
    "_self-check": "_autocomprobar",
    "_home": "_casa",
}

CMD_EN_TO_ES: dict[str, str] = {
    "catalog": "catalogo",
    "sync-shared": "sincronizar-comun",
    "create": "crear",
    "import": "importar",
    "generate": "generar",
    "naming": "nomenclatura",
    "validate": "validar",
    "piece": "pieza",
    "extension": "extension",
    "system-index": "indice-sistema",
    "my-systems": "mis-sistemas",
    "delete": "eliminar",
    "trash": "papelera",
    "restore": "restaurar",
    "duplicate": "duplicar",
    "rename": "renombrar",
    "archive": "archivar",
    "unarchive": "desarchivar",
    "build": "construir",
    "pack": "empaquetar",
    "search": "buscar",
    "info": "info",
    "fetch": "traer",
    "publish": "publicar",
    "session": "sesion",
    "login": "iniciar-sesion",
    "logout": "cerrar-sesion",
    "sync": "sincronizar",
    "cache": "cache",
    "report": "reportar",
    "creator": "creador",
    "scaffold": "andamiar",
    "projects": "proyectos",
    "saved-flows": "flujos-guardados",
    "shortcuts": "accesos",
    "groups": "grupos",
    "completion": "completado",
    "diagnostics": "diagnostico",
    "integration": "integracion",
    "install": "instalar",
    "update": "actualizar",
    "remove": "quitar",
    "status": "estado",
    "verify": "verificar",
    "index": "indice",
    "flow": "flujo",
    "detach": "retirar",
    "undo": "deshacer",
    "mcp": "mcp",
    "connections": "conexiones",
    "git": "git",
    "backup": "respaldo",
    "panel": "panel",
    "linker": "vinculador",
    "plan": "plan",
    "instruction": "instruccion",
    "question": "pregunta",
    "session-state": "estado-sesion",
    "verify-close": "verificar-cierre",
    "pending": "pendientes",
    "tool": "herramienta",
    "area": "area",
}

ALL_EN_TO_ES: dict[str, str] = {**TOOL_EN_TO_ES, **CMD_EN_TO_ES}
ALL_ES_TO_EN: dict[str, str] = {v: k for k, v in ALL_EN_TO_ES.items()}

FLAG_EN_TO_ES: dict[str, str] = {
    "--title": "--titulo",
    "--description": "--descripcion",
    "--family": "--familia",
    "--pieces": "--piezas",
    "--completeness": "--completitud",
    "--implemented": "--implementado",
    "--check": "--comprobar",
    "--apply": "--aplicar",
    "--force": "--forzar",
    "--with-work": "--con-trabajo",
    "--with-catalog": "--con-catalogo",
    "--port": "--puerto",
    "--no-open": "--no-abrir",
    "--background": "--fondo",
    "--keep-alive": "--mantener",
    "--close": "--cerrar",
    "--welcome": "--bienvenida",
    "--seconds": "--segundos",
    "--jobs": "--trabajos",
    "--format": "--formato",
    "--untrack": "--dejar-de-seguir",
    "--frequency": "--frecuencia",
    "--branch": "--rama",
    "--yes": "--si",
    "--dry-run": "--simular",
    "--all": "--todos",
    "--dest": "--destino",
    "--out": "--destino",
    "--mode": "--modo",
    "--note": "--nota",
    "--device": "--equipo",
    "--type": "--tipo",
    "--text": "--texto",
    "--improvement": "--mejora",
    "--keep": "--conservar",
    "--name": "--nombre",
    "--remove": "--quitar",
    "--anonymize": "--anonimizar",
    "--offline": "--sin-red",
    "--read": "--leer",
    "--work-with": "--trabajar-con",
    "--sequence": "--secuencia",
    "--list": "--lista",
    "--backup": "--respaldo",
    "--system": "--sistema",
    "--scope": "--alcance",
    "--projects": "--proyectos",
    "--no-download": "--sin-descargar",
    "--repair": "--reparar",
    "--act": "--acto",
    "--write": "--escribir",
    "--slug": "--slug",
    "--human": "--humano",
    "--reason": "--motivo",
}

SUBACTION_EN_TO_ES: dict[str, dict[str, str]] = {
    "generar": {"template": "plantilla", "from": "desde", "pending": "pendientes"},
    "nomenclatura": {"migrate": "migrar"},
    "pieza": {"add": "agregar", "remove": "quitar"},
    "extension": {"declare": "declarar"},
    "version": {"major": "mayor", "minor": "menor", "patch": "parche"},
    "papelera": {"show": "ver", "empty": "vaciar"},
    "sesion": {"save": "guardar", "delete": "borrar", "show": "ver"},
    "cache": {"clear": "limpiar"},
    "creador": {
        "drafts": "borradores", "pull": "bajar", "push": "subir", "models": "modelos",
        "validate": "validar", "new": "nuevo", "from-spec": "desde-spec", "pack": "empaquetar",
    },
    "proyectos": {"add": "agregar", "remove": "quitar", "scan": "buscar"},
    "flujos-guardados": {
        "save": "guardar", "apply": "aplicar", "delete": "borrar",
        "export": "exportar", "import": "importar", "publish": "publicar", "fetch": "traer",
    },
    "grupos": {
        "save": "guardar", "delete": "borrar", "update": "actualizar",
        "verify": "verificar", "matrix": "matriz", "apply-flow": "aplicar-flujo",
    },
    "integracion": {"add": "agregar", "remove": "quitar"},
    "flujo": {
        "list-presets": "listar-presets", "save-as": "guardar-como",
        "activate": "activar", "delete": "borrar",
    },
    "conexiones": {"show": "ver", "connect": "conectar", "disconnect": "desconectar"},
    "git": {"show": "ver", "ignore": "ignorar", "track": "subir"},
    "respaldo": {
        "show": "ver", "token": "token", "configure": "configurar",
        "test": "probar", "now": "ahora", "remove": "quitar", "if-due": "si-toca",
    },
    "usar": {"previous": "anterior"},
    "_casa": {"migrate": "migrar"},
    "vinculador": {"route": "ruta", "map": "mapa", "classify": "clasificar"},
    "plan": {
        "new": "nuevo", "approve": "aprobar", "list": "listar", "status": "estado",
        "next": "siguiente", "advance": "avanzar", "block": "bloquear",
        "derive-batch": "derivar-lote", "close": "cerrar", "index": "indice",
    },
    "instruccion": {
        "new": "nuevo", "approve": "aprobar", "list": "listar", "status": "estado",
        "context": "contexto", "close": "cerrar",
    },
    "pregunta": {
        "open": "abrir", "list": "listar", "resolve": "resolver", "discard": "descartar",
    },
    "herramienta": {
        "propose": "proponer", "promote": "promover", "retire": "retirar", "list": "listar",
    },
    "area": {"new": "nuevo", "list": "listar", "index": "indice"},
}

CHOICE_EN_TO_ES: dict[str, dict[str, str]] = {
    "--modo": {
        "create": "crear", "adapt": "adaptar", "auto": "auto",
        "manual": "manual", "read_by_default": "leer_por_defecto",
        "work_with": "trabajar_con", "sequence": "secuencia",
    },
    "--formato": {"text": "texto", "json": "json"},
    "--tipo": {"issue": "problema", "improvement": "mejora", "question": "duda"},
    "--alcance": {"all": "todo", "tool": "herramienta", "projects": "proyectos", "shortcuts": "accesos"},
    "--frecuencia": {"change": "cambio", "daily": "diaria", "weekly": "semanal", "manual": "manual"},
}

CANONICAL_COMMANDS: tuple[str, ...] = tuple(sorted(
    k for k in ALL_EN_TO_ES if not k.startswith("_")
))

CANONICAL_WITH_IDS: tuple[str, ...] = (
    "install", "update", "remove", "validate", "system-index", "version", "piece", "build", "scaffold",
)


def extract_lang_flag(argv: list[str]) -> tuple[str | None, list[str]]:
    """Extract optional global --lang <code|=> flag before subcommand parsing."""
    lang: str | None = None
    out: list[str] = []
    i = 0
    while i < len(argv):
        tok = argv[i]
        if tok == "--lang" and i + 1 < len(argv):
            lang = argv[i + 1]
            i += 2
            continue
        if tok.startswith("--lang="):
            lang = tok.split("=", 1)[1]
            i += 1
            continue
        out.append(tok)
        i += 1
    return lang, out


def normalize_argv(argv: list[str]) -> list[str]:
    """Translate canonical English CLI verbs, flags, sub-actions and choice values to internal parser tokens."""
    if not argv:
        return []
    args = list(argv)
    cmd_es = ALL_EN_TO_ES.get(args[0], args[0])
    args[0] = cmd_es
    sub_map = SUBACTION_EN_TO_ES.get(cmd_es, {})
    sub_pos = 2 if cmd_es in ("pieza", "extension", "version") else 1
    if len(args) > sub_pos and not args[sub_pos].startswith("-"):
        args[sub_pos] = sub_map.get(args[sub_pos], args[sub_pos])
    out = [args[0]]
    i = 1
    while i < len(args):
        tok = args[i]
        if tok == "--all" and cmd_es == "proyectos":
            out.append("--todo")
            i += 1
            continue
        if tok.startswith("--") and "=" in tok:
            flag, val = tok.split("=", 1)
            mapped_flag = FLAG_EN_TO_ES.get(flag, flag)
            mapped_val = CHOICE_EN_TO_ES.get(mapped_flag, {}).get(val, val)
            out.append(f"{mapped_flag}={mapped_val}")
            i += 1
            continue
        mapped_flag = FLAG_EN_TO_ES.get(tok, tok)
        out.append(mapped_flag)
        if mapped_flag in CHOICE_EN_TO_ES and i + 1 < len(args):
            nxt = args[i + 1]
            out.append(CHOICE_EN_TO_ES[mapped_flag].get(nxt, nxt))
            i += 2
            continue
        i += 1
    return out
