"""Next-step hints for known error messages (CLI stderr and panel error payload).

The contract never gets looser; what improves is the feedback: each hint tells the
person what is expected and the concrete next step (command or doc). Each entry
carries `ejemplo`, a real message its `patron` must match — contract-tested in
`test_error_hints.py` so patterns cannot drift away from real messages.
"""
from __future__ import annotations

import re

DOC_ESPEC = "motor/docs/ESPECIFICACION.md"
DOC_NOMEN = "motor/docs/NOMENCLATURA.md"
DOC_GENERADOR = "motor/docs/GENERADOR.md"

# (patron, hint, doc, ejemplo): patterns match anywhere in the message so composite
# multi-error reports hint at their first known sub-error.
HINTS = (
    # ── manifiesto (sistema.uxyn.json) ──
    ("manifiesto_formato: debe ser 1",
     "es la versión del protocolo: déjala en 1; revisa el resto del manifiesto con uxyngraphar validar <id>",
     DOC_ESPEC, "manifiesto_formato: debe ser 1"),
    ("id: kebab-case ASCII",
     "el id son 2–5 palabras en minúsculas unidas por guiones, p. ej. «revisor-de-pruebas»",
     DOC_NOMEN, "id: kebab-case ASCII (a-z, 0-9, guiones)"),
    ("version: semver X\\.Y\\.Z",
     "tres números separados por puntos, p. ej. «1.0.0»; la sube sola: uxyngraphar version <id> menor --nota «…»",
     DOC_ESPEC, "version: semver X.Y.Z"),
    ("(?:titulo|descripcion): obligatorio \\(texto\\)",
     "escríbelo en sistema.uxyn.json; el título debe ser las palabras del id, en orden y con tildes",
     DOC_NOMEN, "titulo: obligatorio (texto)"),
    ("motor: requisito",
     "declara el motor mínimo que entiende tu sistema y su techo, p. ej. «>=1.0,<2» (el techo evita motores futuros incompatibles)",
     DOC_ESPEC, "motor: requisito «>=X.Y» o, con techo, «>=X.Y,<Z»"),
    ("motor: requiere",
     "el manifiesto pide un motor más nuevo que el tuyo: actualiza el kit (o baja el requisito si sabes que funciona)",
     DOC_ESPEC, "motor: requiere >=2.0, este motor es 1.13.2"),
    ("admite motores que no entienden",
     "sube el mínimo de «motor» al que indica el error: tu sistema usa piezas o campos más nuevos de lo que declaras",
     DOC_ESPEC, "motor: «>=1.0» admite motores que no entienden lo que usa (hace falta >=1.1)"),
    ("sin techo; declara también la siguiente versión mayor",
     "añade el techo que sugiere el propio error, p. ej. «>=1.0» pasa a «>=1.0,<2»",
     DOC_ESPEC, "motor: «>=1.0» sin techo; declara también la siguiente versión mayor («>=1.0,<2»)"),
    ("activacion: ",
     "las frases de activación son cómo se invoca el sistema: la primera es el id y otra, el id con espacios (p. ej. «revisor de pruebas»)",
     DOC_NOMEN, "activacion: lista no vacía de frases"),
    ("activacion «.*»: repetida en",
     "las frases de activación no se repiten entre sistemas: hazla más específica o elimínala",
     DOC_NOMEN, "activacion «revisar pruebas»: repetida en otro-sistema"),
    ("activacion «.*»: está dentro de",
     "dos sistemas no pueden invocarse con frases que se contengan: alarga o cambia una de las dos",
     DOC_NOMEN, "activacion «revisar»: está dentro de «revisar pruebas» (revisor-de-pruebas)"),
    ("activacion «.*»: al menos dos palabras",
     "una sola palabra solo si está en «frases_de_una_palabra»; añade contexto (p. ej. «revisar pruebas»)",
     DOC_NOMEN, "activacion «revisar»: al menos dos palabras (o un término de «frases_de_una_palabra»)"),
    ("activacion «.*»: minúsculas ASCII",
     "sin tildes, signos ni mayúsculas: las frases se comparan tal cual al invocar",
     DOC_NOMEN, "activacion «revisión»: minúsculas ASCII sin tildes ni signos"),
    ("entrada: debe ser",
     "déjala literal «readme.uxyn.md»: es la puerta de entrada que abre cualquier agente",
     DOC_ESPEC, "entrada: debe ser «readme.uxyn.md»"),
    ("verificaciones: ",
     "cada entrada es la ruta de un script real del sistema, p. ej. «scripts/verificar-integridad.py»",
     DOC_ESPEC, "verificaciones: lista de «scripts/*.py»"),
    ("verificación inexistente: ",
     "«verificaciones» solo apunta a scripts que existan: crea el script o quítalo de la lista",
     DOC_ESPEC, "verificación inexistente: scripts/verificar-x.py"),
    ("permisos: obligatorio",
     "copia la forma de un sistema de referencia: rutas {protegidas, fuera_de_ia} y acciones {agente, solo_persona}",
     DOC_ESPEC, "permisos: obligatorio, objeto {rutas: {protegidas, fuera_de_ia}, acciones: {agente, solo_persona}}"),
    ("permisos\\.rutas",
     "cada clave es una lista de rutas (globs) relativas al trabajo del sistema, p. ej. [\"secretos/**\"]",
     DOC_ESPEC, "permisos.rutas: objeto con protegidas, fuera_de_ia"),
    ("permisos\\.acciones",
     "solo acciones de scripts del propio sistema («scripts/x.py [subcomando]»); el texto libre va en limites.uxyn.md",
     DOC_ESPEC, "permisos.acciones.agente: lista de «scripts/….py [subcomando]» "
                "(o []; texto libre no vale — va en limites.uxyn.md / permisos.uxyn.md «Por qué»)"),
    ("alcance: obligatorio",
     "«problemas» lista lo que resuelve ({id, descripcion}) y «fuera_de_alcance» lo que no ({tema, derivar_a})",
     DOC_ESPEC, "alcance: obligatorio, objeto con «problemas» y «fuera_de_alcance»"),
    ("alcance\\.problemas",
     "cada problema es {\"id\": kebab-case, \"descripcion\": texto}; el id se cita luego en sistema.uxyn.md «Problemas que cubre»",
     DOC_ESPEC, "alcance.problemas[0]: {id: kebab-case, descripcion: texto}"),
    ("alcance\\.fuera_de_alcance",
     "cada entrada es {\"tema\": texto, \"derivar_a\": id de sistema o null}",
     DOC_ESPEC, "alcance.fuera_de_alcance[0]: {tema: texto, derivar_a: id de sistema o null}"),
    ("^piezas: ",
     "«piezas» admite solo las estándar (proceso, skills, componentes, herramientas, andamiaje, plantillas, "
     "referencia, ejemplos, pruebas, cambios); lo propio va en «extensiones»",
     DOC_ESPEC, "piezas: «limites» no es una pieza; limites.uxyn.md es parte del núcleo (quítala de «piezas»)"),
    ("el manifiesto debe ser un objeto JSON",
     "revisa comillas y comas del sistema.uxyn.json (JSON estricto, sin comas finales)",
     DOC_ESPEC, "el manifiesto debe ser un objeto JSON"),
    ("es el texto de la base; escribe el del sistema",
     "sustituye el texto de la plantilla por el contenido real de tu sistema",
     DOC_ESPEC, "titulo: «Plantilla» es el texto de la base; escribe el del sistema"),
    # ── núcleo de archivos ──
    ("falta \\S+\\.uxyn\\.md",
     "los cinco archivos del núcleo son obligatorios (readme, sistema, memorias, límites y permisos .uxyn.md); "
     "el generador te guía: uxyngraphar generar pendientes <id>",
     DOC_GENERADOR, "falta limites.uxyn.md"),
    ("falta la sección «## ",
     "añade el encabezado exacto que pide el error (con «## » y sin renombrar nada más)",
     DOC_ESPEC, "sistema.uxyn.md: falta la sección «## Qué resuelve»"),
    ("marcadores sin rellenar \\(",
     "rellena o elimina los {{…}}; «uxyngraphar generar pendientes <id>» los lista con archivo y línea",
     DOC_GENERADOR, "plantillas/prueba.md: marcadores sin rellenar ({{id}})"),
    ("integridad: \\{",
     "la integridad no se repara a mano: reconstruye (uxyngraphar construir <id>) o reinstala desde el catálogo",
     DOC_ESPEC, 'integridad: {"alterados": [], "faltantes": []}'),
    ("no va en el catálogo: lo genera la construcción",
     "es un archivo generado: bórralo de la carpeta del catálogo; reaparece solo al construir o empaquetar",
     DOC_ESPEC, "integridad.uxyn.json no va en el catálogo: lo genera la construcción"),
    ("la carpeta se llama «.*» pero el id es",
     "renombra la carpeta para que coincida exactamente con el «id» del manifiesto",
     DOC_ESPEC, "la carpeta se llama «otra» pero el id es «revisor-de-pruebas»"),
    ("inexistente: plantillas/",
     "crea la plantilla que falta (plantillas/<tipo>.md) o quita esa ficha del manifiesto",
     DOC_ESPEC, "fichas.prueba.plantilla inexistente: plantillas/prueba.md"),
    ("nombre de archivo: ASCII y sin espacios|nombre de archivo no ASCII o con espacios",
     "kebab-case ASCII, sin espacios ni tildes (requisito de portabilidad del protocolo); renómbralo y repite",
     DOC_ESPEC, "nombre de archivo: ASCII y sin espacios"),
    ("existe pero «.*» no está en «piezas»",
     "añade esa pieza al manifiesto («piezas») o declara la carpeta como extensión: "
     "uxyngraphar extension <id> declarar <carpeta> «para qué sirve»",
     DOC_ESPEC, "proceso/: existe pero «proceso» no está en «piezas»"),
    ("declarada pero falta",
     "declara solo piezas que existan: créala con uxyngraphar pieza <id> agregar <pieza> o quítala de «piezas»",
     DOC_GENERADOR, "pieza «proceso»: declarada pero falta proceso/"),
    # ── nomenclatura ──
    ("id «.*»: de 2 a 5 palabras",
     "en español, kebab-case, sin verbos ni abreviaturas, empezando por el objeto gobernado (p. ej. «revision-de-commits»)",
     DOC_NOMEN, "id «Calidad-de-codigo»: de 2 a 5 palabras en minúsculas ASCII sin dígitos, unidas por guiones, "
                "máximo 40 caracteres"),
    ("id «.*»: empieza por el objeto gobernado",
     "quita el verbo inicial: di qué gobierna, no qué se hace (p. ej. «limpieza-de-commits» en vez de «limpiar-commits»)",
     DOC_NOMEN, "id «limpiar-commits»: empieza por el objeto gobernado, no por un verbo ni por el nombre del kit"),
    ("prefijo «.*»: exactamente 3 letras mayúsculas",
     "3 letras únicas en todo el catálogo, p. ej. «RPR»; al crear o duplicar, el kit lo propone solo",
     DOC_NOMEN, "fichas.prueba.prefijo «PR»: exactamente 3 letras mayúsculas"),
    ("prefijo «.*»: ya lo usa",
     "elige otro prefijo de 3 letras: los prefijos son únicos en todo el catálogo",
     DOC_NOMEN, "fichas.prueba.prefijo «PRN»: ya lo usa otro-sistema.prueba"),
    ("prefijo «.*»: reservado",
     "ese prefijo está reservado: elige otro de 3 letras únicas en el catálogo",
     DOC_NOMEN, "fichas.prueba.prefijo «UXN»: reservado"),
    ("fuera del vocabulario de NOMENCLATURA\\.md",
     "usa el vocabulario de status de la doc; los válidos de cada sistema se ven con uxyngraphar nomenclatura",
     DOC_NOMEN, "fichas.prueba: status «borrador» fuera del vocabulario de NOMENCLATURA.md"),
    ("título «.*»: sin paréntesis ni subtítulos",
     "el matiz va en «descripcion»; el título se deriva del id",
     DOC_NOMEN, "título «Rutas de API (backend)»: sin paréntesis ni subtítulos (el matiz va en la descripción)"),
    ("^scripts/.*\\.py: <tema>\\.py",
     "renómbralo por su tema: <tema>.py, <tema>_<aspecto>.py o verificar-<tema>.py (sustantivo, no verbo)",
     DOC_NOMEN, "scripts/limpiar.py: <tema>.py, <tema>_<aspecto>.py o verificar-<tema>.py"),
    ("no encuentro un prefijo libre para",
     "elige a mano un prefijo de 3 mayúsculas libre y decláralo en la ficha",
     DOC_NOMEN, "no encuentro un prefijo libre para «mi-sistema»: elígelo a mano"),
    # ── construir, empaquetar y publicar ──
    (": el catálogo no valida:",
     "corrige los errores listados; «uxyngraphar generar pendientes <id>» te da la siguiente acción concreta",
     DOC_GENERADOR, "mi-sistema: el catálogo no valida: version: semver X.Y.Z"),
    (": la construcción no valida:",
     "el resultado construido también debe validar (incluye la integridad); corrige y repite «uxyngraphar construir <id>»",
     DOC_GENERADOR, "mi-sistema: la construcción no valida: integridad: {}"),
    (": el artefacto no valida:",
     "el zip se genera solo con uxyngraphar empaquetar <id> (orden, fecha y permisos reproducibles); nunca lo armes a mano",
     DOC_ESPEC, "mi-sistema: el artefacto no valida: sobran [extra.md]"),
    ("el sistema tiene errores:",
     "cada línea bloquea publicar; «uxyngraphar validar <id>» los repasa y «generar pendientes <id>» dice por dónde empezar",
     DOC_GENERADOR, "el sistema tiene errores:\nfichas.prueba.prefijo «PR»: exactamente 3 letras mayúsculas"),
    ("sin red \\(UXYNGRAPHAR_SIN_RED\\)",
     "tienes el modo sin red activado: quita la variable UXYNGRAPHAR_SIN_RED para usar el servidor",
     "", "sin red (UXYNGRAPHAR_SIN_RED)"),
    ("ya está publicada; las versiones no se reemplazan",
     "sube la versión del sistema (uxyngraphar version <id> parche --nota «…») y vuelve a publicar",
     DOC_GENERADOR, "servidor: X/Y@1.0.0 ya está publicada; las versiones no se reemplazan (sube la versión)"),
    ("no tiene la versión ",
     "consulta las versiones disponibles: uxyngraphar info <editor>/<id>",
     DOC_ESPEC, "«uxyngraphar/mi-sistema» no tiene la versión 9.9.9"),
    ("existe con varios editores",
     "antepon el editor: <editor>/<id>",
     DOC_ESPEC, "«mi-sistema» existe con varios editores (ana, uxyngraphar): usa editor/id"),
    ("requiere motor ",
     "tu motor es más viejo que el sistema: actualiza el kit o elige otra versión (uxyngraphar info <editor>/<id> lista las compatibles)",
     DOC_ESPEC, "mi-sistema@1.1.0 requiere motor >=1.2 (este es 1.13.2)"),
    ("flujo\\.uxyn\\.json no cambió:",
     "el cambio no se aplicó: corrige lo listado y repite la operación",
     DOC_ESPEC, "flujo.uxyn.json no cambió:\n  modo: inválido"),
    # ── panel y API ──
    ("falta el campo «",
     "suele ser un pedido incompleto del panel: repite la acción desde la interfaz; si persiste, repórtalo (uxyngraphar reportar)",
     "", "falta el campo «repo»"),
    ("el campo «.*» debe ser",
     "el tipo del dato no es el esperado: repite la acción; si persiste, repórtalo (uxyngraphar reportar)",
     "", "el campo «limite» debe ser un número entero (llegó «diez»)"),
    ("referencia «.*»: usa id, editor/id",
     "formatos válidos: «id», «editor/id» o «editor/id@1.2.3»",
     DOC_ESPEC, "referencia «x@y»: usa id, editor/id o editor/id@X.Y.Z"),
)

_COMPILED = tuple((re.compile(patron, re.MULTILINE), pista, doc) for patron, pista, doc, _ in HINTS)


def hint_for(message: str) -> tuple[str, str]:
    """Return `(hint, doc)` for the first known pattern in `message`, or ("", "") when none matches."""
    text = str(message or "")
    for patron, pista, doc in _COMPILED:
        if patron.search(text):
            return pista, doc
    return "", ""


# 1.x Spanish aliases
PISTAS = HINTS
pista_para = hint_for
