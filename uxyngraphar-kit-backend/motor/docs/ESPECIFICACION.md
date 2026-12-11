# Especificación del protocolo de sistemas — versión 1

Esta es la versión 1 del **protocolo** de sistemas de gobernanza (manifiesto `manifiesto_formato` 1, `flujo.uxyn.json` formato 1). Su núcleo obligatorio incluye las **memorias** (`memorias.uxyn.md` y `scripts/uxyn/memorias.py`) y los **límites y permisos** (`limites.uxyn.md`, `permisos.uxyn.md` y el campo `permisos`). Es independiente de la versión de la **herramienta** (`motor/VERSION`, hoy 1.x): la herramienta puede publicar versiones nuevas sin cambiar el protocolo, y el protocolo solo cambia de versión cuando un sistema o un `flujo.uxyn.json` válidos dejan de serlo.

Validadores: [`especificacion.py`](../facades/catalog/especificacion.py) (sistema y flujo), [`piezas.py`](../facades/catalog/piezas.py) (una función por pieza estándar) y [`sistemas-de-gobernanza/_base/scripts/uxyn/uxyn_base.py`](../../governance-systems/_base/scripts/uxyn/uxyn_base.py) (manifiesto e integridad; cada sistema lleva su propia copia en `scripts/uxyn/`).

**Cómo leer esto.** La validación distingue tres compuertas y cada una bloquea una cosa distinta:

| Compuerta       | Qué revisa                                        | Qué bloquea            |
| --------------- | ------------------------------------------------- | ---------------------- |
| **Estructura**  | Manifiesto, archivos del núcleo, formas y rutas    | Instalar **y** publicar |
| **Nomenclatura**| Ids, títulos, prefijos, activación, nombres        | Publicar               |
| **Contenido** («implementado», §2.6) | Mínimos de contenido real    | Publicar               |

Un **error** (bloquea) no es lo mismo que un **aviso** (solo recomienda, §2.2). En la CLI, `uxyngraphar validar <id>` resume el «camino a publicar» por compuerta y `uxyngraphar generar pendientes <id>` da la siguiente acción concreta; los errores traen una pista con el paso siguiente. El recorrido completo para quien crea sistemas está en el manual web, sección «Crear».

## 1. Estructura en un repo

```
<raiz-app>/
  AGENTES.md · AGENTS.md · CLAUDE.md   el mismo bloque generado entre <!-- uxyngraphar:inicio --> y <!-- uxyngraphar:fin -->
  uxyngraphar/                    todo uxyngraphar en una sola carpeta
    indice.uxyn.md                     generado por el motor
    flujo.uxyn.json                    lo edita solo una persona (activo)
    flujos/                       presets nombrados del proyecto (opcional)
    sistemas-de-gobernanza/<id>/                un sistema (inmutable; lo escribe solo el motor)
    trabajo/<id>/                 trabajo de cada sistema (editable)
      ajustes.json                opcional: sobrescribe «ajustes» del manifiesto
      memorias/MEM-…md            memorias del proyecto para ese sistema (§2.3); las propone el agente, las aprueba la persona
      <estado>/<ficha>.md         sistema con un solo tipo de ficha (p. ej. decisiones-de-arquitectura/completadas/ADR-…md)
      <tipo>/<estado>/<ficha>.md  tipo con carpeta propia (p. ej. instrucciones-aprobadas/instrucciones/pendientes/INS-…md)
```

Sin números delante de las carpetas ni carpetas por fecha: la fecha va en el id de la ficha.

Un sistema resuelve su trabajo como `<carpeta-del-sistema>/../../trabajo/<id>/`.

## 2. Sistema: el protocolo

La base (`sistemas-de-gobernanza/_base/`) es un **protocolo con un listón de contenido**: fija cómo se organiza un sistema y, desde el motor 1.6.0, el mínimo de contenido para considerarlo *implementado* (§2.6); el tema y la forma concreta del contenido son del autor. Cada sistema es un monolito autosuficiente y especializado (un conjunto acotado de problemas o acciones): copiar su carpeta a otro `.uxyngraphar/sistemas-de-gobernanza/` basta para usarlo, y cada pieza se agrega, mejora o quita sin tocar las demás. Tres niveles:

**Nivel 1. Núcleo obligatorio** (lo único que da errores si falta):

```
<id>/
  sistema.uxyn.json                    manifiesto (§3): identidad, alcance, piezas y extensiones
  readme.uxyn.md                       entrada del agente: bloque generado entre <!-- uxyngraphar:entrada:inicio --> y
                                  <!-- uxyngraphar:entrada:fin --> a partir del manifiesto; el resto es libre del autor
  sistema.uxyn.md                      ficha de descripción (§2.1)
  memorias.uxyn.md                     qué conviene recordar del proyecto al trabajar con el sistema (§2.3)
  limites.uxyn.md                      reglas duras y cuándo detenerse a preguntar (§2.4)
  permisos.uxyn.md                     qué hace el agente solo, qué decide una persona y qué rutas no toca (§2.4)
  scripts/uxyn/                  infraestructura común (nace de sistemas-de-gobernanza/_base): uxyn_base.py, uxyn_fichas.py, fichas.py,
                                  uxyn_memorias.py, memorias.py, uxyn_mejoras.py, mejoras.py, uxyn_permisos.py, verificar.py,
                                  verificar-integridad.py, andamiar.py
  integridad.uxyn.json                 solo en sistemas construidos/instalados (§4)
```

**Nivel 2. Piezas estándar** (opcionales; se declaran en «piezas»; si existen, siguen su forma — §2.2):

| Pieza | Ruta | Forma |
|-------|------|-------|
| `proceso` | `proceso/<fase>.md` | una fase por archivo, en el orden de «proceso»; frontmatter `fase`, `resuelve`, `skills`; secciones «Objetivo», «Pasos», «Criterio de salida» (y «Entradas») |
| `skills` | `skills/<nombre>/SKILL.md` | frontmatter `name` (= carpeta), `description`, `resuelve`; obligatorias «Cuándo usarla», «Pasos»; recomendadas «Cuándo no usarla», «Entradas», «Validación», «Resultado»; la carpeta puede llevar más archivos. Calidad: [`CALIDAD-DE-SKILLS.md`](CALIDAD-DE-SKILLS.md) |
| `componentes` | `COMPONENTES.md` | `# Componentes`; una sección `## <componente>` por pieza conceptual |
| `herramientas` | `HERRAMIENTAS.md` | `# Herramientas`; documenta cada script ejecutable de `scripts/` (aviso si falta alguno) |
| `andamiaje` | `andamiaje/<variante>/` | una carpeta por variante de «andamiaje»; `__nombre__` en rutas; `{{nombre}}`, `{{Nombre}}`, `{{nombreCamel}}` en el contenido; los archivos que no son `.md` llevan el sufijo `.plantilla`, que se quita al crearlos (el typecheck y los linters del proyecto no los toman por código) |
| `plantillas` | `plantillas/` | plantillas de fichas (§3.1) y documentos que el sistema copia al trabajo |
| `referencia` | `referencia/` | guías de consulta (`.md`) |
| `ejemplos` | `ejemplos/` | casos resueltos de principio a fin (`.md`) |
| `pruebas` | `pruebas/test_*.py` | pruebas propias con `unittest`, ejecutables desde la carpeta del sistema sin el motor |
| `cambios` | `CHANGELOG.md` | `# Cambios`; una sección `## X.Y.Z` por versión (aviso si falta la actual) |

**Nivel 3. Extensiones libres:** carpetas o archivos de primer nivel propios del sistema, declarados en «extensiones» con una frase de para qué sirven. Solo cumplen las reglas de portabilidad.

Cualquier otra entrada de primer nivel es una carpeta propia sin declarar: en el catálogo y en los borradores es un **aviso** (`uxyngraphar indice-sistema <id>` la declara sola con una frase provisional, y `uxyngraphar extension <id> declarar <carpeta> "<frase>"` con la tuya) y **para publicar es un error** (`validar --implementado`). Nunca hace falta borrarla ni moverla. «extensiones» escrita como lista de nombres (`["prompts", "config"]`) se acepta con aviso, `indice-sistema` la convierte en objeto y para publicar debe ser objeto. Los scripts propios del sistema van en `scripts/` (fuera de `scripts/uxyn/`).

### 2.1 `sistema.uxyn.md`

Empieza por `# <título>` y una o dos frases de lo que garantiza; después, «Rol del agente» (quién es el agente con este sistema, de qué responde y cómo decide; la introducción puede hacer ese papel si lo dice). Secciones obligatorias: «Qué resuelve», «Problemas que cubre» (cita cada id de `alcance.problemas` entre comillas invertidas), «Fuera de alcance», «Cuándo usarlo», «Entradas y salidas». Recomendadas: «Cuándo no usarlo», «Sistemas complementarios».

### 2.2 Errores y avisos

El validador separa lo que rompe el sistema de lo que solo orienta:

- **Errores:** falta un archivo del núcleo; marcadores `{{…}}` en el núcleo (`sistema.uxyn.json`, `readme.uxyn.md`, `sistema.uxyn.md`, `memorias.uxyn.md`, `limites.uxyn.md`, `permisos.uxyn.md`); secciones obligatorias de `sistema.uxyn.md`, `memorias.uxyn.md` o `limites.uxyn.md`; bloque de `permisos.uxyn.md` desfasado; `permisos` inválido o que cita scripts inexistentes; `limites` en «piezas» o `protegidos`/`fuera_de_ia` sueltos; un tipo de ficha con carpeta `memorias` o prefijo `MEM`; bloque de entrada del README desfasado (`uxyngraphar indice-sistema <id>` lo regenera); una pieza declarada que falta o no sigue su forma; una pieza presente sin declarar; una fase o skill citada que no existe; un `resuelve` que cita un problema inexistente; una extensión declarada que falta; portabilidad. Si el manifiesto solo falla por «extensiones», el resto se valida igual.
- **Avisos:** más de 5 problemas (posible sistema generalista); un problema que no cubre ninguna fase ni skill; una skill sin `resuelve`; una skill sin sección recomendada («Cuándo no usarla», «Entradas», «Validación», «Resultado»); indicios de riesgo en el cuerpo de una skill (`curl|sh`, secretos literales); piezas recomendadas para la familia que faltan; marcadores en piezas opcionales; scripts sin documentar en `HERRAMIENTAS.md`; `scripts/uxyn/` distinto de `_base`.

`uxyngraphar validar --completitud` muestra, por sistema, las piezas presentes, las recomendadas que faltan y las extensiones.

### 2.6 Núcleo implementado (motor 1.6.0)

Validar dice si un sistema *cumple el protocolo*; la compuerta **implementado** (`uxyngraphar validar <id> --implementado`, `implementado.evaluar`) dice si su contenido basta para que cualquier agente trabaje con él. Se aplica al crear con uxyn, al marcar «listo» y al publicar (el servidor no publica sin ella). El protocolo sigue siendo v1.

- **Errores** (bloquean): texto sin rellenar (`{{…}}`, `TODO`, `FIXME`, «por definir») en el núcleo, `proceso/`, `skills/`, `ejemplos/`, `CHANGELOG.md`, `HERRAMIENTAS.md` o `COMPONENTES.md`; `alcance.problemas` vacío; menos de 2 temas en `fuera_de_alcance` (cada uno con `derivar_a`, o `null`) o de 2 frases de `activacion`; `sistema.uxyn.md` sin «Rol del agente» (o introducción equivalente) o con una sección obligatoria casi vacía; un problema sin explicar en `sistema.uxyn.md` o sin fase ni skill que lo cubra; `limites.uxyn.md` con menos de 5 reglas numeradas o de 3 casos en «Cuándo detenerse y preguntar»; `memorias.uxyn.md` con menos de 2 puntos en «Qué recordar» o en «Qué no recordar»; `permisos.uxyn.md` sin su bloque; sin al menos una fase (con «Objetivo», «Pasos» —2 o más— y «Criterio de salida»), una skill, un ejemplo y `CHANGELOG.md`; scripts propios sin `HERRAMIENTAS.md` o sin pruebas; citar archivos de otro sistema instalado (`sistemas-de-gobernanza/<otro>/`) fuera de `ejemplos/`, `referencia/`, `plantillas/` y `andamiaje/`: los sistemas solo se combinan con flujos.
- **Avisos** (solo se muestran, no impiden publicar): núcleo de menos de 9 KB; menos de 3 fases o de 2 skills; fases con menos de 3 pasos; más de 5 problemas (conviene dividir el sistema y unirlo con un flujo); `permisos.uxyn.md` sin «Por qué»; `readme.uxyn.md` sin parte del autor.

Los sistemas publicados antes de la compuerta, o que no la pasan, llevan en el Mercado un aviso permanente («por debajo de implementado»), sin plazo.

**Crear a partir de archivos** (`uxyngraphar importar … --modo auto|crear|adaptar`): el origen nunca se toca. `crear` hace un sistema nuevo con el esqueleto completo y coloca encima los archivos de la persona byte a byte; `adaptar` (el material ya es un sistema) conserva id, versión y todos los archivos y solo añade o adapta el núcleo: fuera del núcleo y del manifiesto no cambia nada. Ambos devuelven un **informe de preservación** (N/N archivos, sha256 de origen y destino por archivo, y si llegó idéntico, fusionado o con el bloque generado al día); si se perdiera alguno, la importación se cancela.

### 2.7 Propuestas de mejora

El sistema instalado no se edita nunca. Si se queda corto o falla, el agente del proyecto escribe una propuesta con `python3 $P/scripts/uxyn/mejoras.py nueva --slug … --titulo … --que …` en `.uxyngraphar/trabajo/<id>/propuestas-de-mejora/PMS-AAAAMMDD-<slug>.md` (carpeta y prefijo `PMS` reservados: ningún tipo de ficha puede usarlos). Puede llevar un diff **de archivos del propio sistema** (nunca código del proyecto; el script lo comprueba). La persona la envía con `uxyngraphar reportar <id> --mejora PMS-…` (vista previa obligatoria); llega a «Sugerencias» del autor, uxyn la convierte en una propuesta de cambios, el autor la acepta o rechaza y, si acepta, publica una versión nueva que los proyectos reciben con `uxyngraphar actualizar`.

### 2.3 Memorias

Cada sistema lleva en su núcleo `memorias.uxyn.md`: empieza por `# Memorias`, una o dos frases y las secciones obligatorias «Qué recordar» y «Qué no recordar», con la guía propia del tema (qué dato del proyecto necesita el sistema y se pierde entre conversaciones, y qué no vale la pena memorizar porque ya vive en fichas, código u otro sistema).

Las memorias de cada proyecto viven en `.uxyngraphar/trabajo/<id>/memorias/<MEM-AAAAMMDD-slug>.md` (fuera del sistema, que es inmutable) y se gestionan con `scripts/uxyn/memorias.py` (`listar [--vigentes|--status S] [--json]`, `ver`, `nueva`, `aprobar --humano`, `archivar --humano`). Frontmatter:

```yaml
id: MEM-20261111-orm-sin-migraciones
status: propuesta          # propuesta | vigente | archivada
fecha: 2026-11-11
autor: agente              # agente | persona
fuente: "pedido del 11/11"
valida_hasta: null         # AAAA-MM-DD opcional; caducada = no se aplica
aprobada_por: persona      # la pone `aprobar` en las memorias del agente
```

- El agente las lee **siempre** al activar el sistema (paso del bloque de entrada, §6), aplica las vigentes no caducadas y trata las propuestas solo como contexto.
- El agente solo crea memorias `propuesta`. `vigente` y `archivada` son de la persona (`--humano`, como `solo_humano` en §3.1, o el panel). Las que crea la persona con `--humano` nacen `vigente`.
- `verificar.py` valida id, status, autor y que ninguna memoria del agente esté vigente sin `aprobada_por: persona`; avisa de las vigentes caducadas.
- La carpeta `memorias` y el prefijo `MEM` están reservados: ningún tipo de ficha los usa y `fichas.py` no lista lo que hay en `memorias/`.

### 2.4 Límites y permisos

Cada sistema lleva en su núcleo:

- `limites.uxyn.md`: empieza por `# Límites`, al menos una regla dura numerada («1. …») y la sección obligatoria «## Cuándo detenerse y preguntar». Las reglas se cumplen en todo el trabajo; romper una lo decide una persona.
- `permisos.uxyn.md`: empieza por `# Permisos`; lleva un bloque entre `<!-- uxyngraphar:permisos:inicio -->` y `<!-- uxyngraphar:permisos:fin -->` generado desde `permisos` del manifiesto (§3; `uxyngraphar indice-sistema <id>` lo regenera junto con el del README) con tres secciones: «El agente puede», «Solo una persona» y «Rutas». El resto es del autor (p. ej. «## Por qué»).

Reglas:

- **Solo una persona**, además de lo declarado en `permisos.acciones.solo_persona`: `memorias.py aprobar|archivar` y los status `solo_humano` de cada tipo de ficha (§3.1). El agente no las ejecuta: se detiene y se las pide a la persona.
- **El agente puede**, además de lo declarado en `permisos.acciones.agente`: `memorias.py listar|ver|nueva` y, si hay fichas, `fichas.py nueva|estado` salvo los status de la persona.
- Una acción es `scripts/….py [subcomando]`; declarada sin subcomando cubre todo el script. No puede estar a la vez en `agente` y `solo_persona`.
- Los scripts propios llaman a `uxyn_permisos.exigir(sistema, "scripts/x.py subcomando")` antes de una acción de la persona: si no la ejecuta una persona (terminal interactiva o `UXYNGRAPHAR_HUMANO=1`), falla con `PermissionError`. El validador avisa de un script con acciones `solo_persona` que nunca llama a `exigir`.
- **Rutas** (relativas a `trabajo/<id>/`): `protegidas` → reglas `deny` de escritura; `fuera_de_ia` → exclusiones de IA (§6.1). `ajustes.uxyn.json` puede crearlo o actualizarlo el agente tras proponer los valores y recibir confirmación explícita de la persona en el chat.
- `verificar.py` comprueba que `limites.uxyn.md` y `permisos.uxyn.md` existen, que el bloque de permisos está al día y que los scripts citados existen.

### 2.5 Portabilidad

- Ningún script importa nada de fuera de la carpeta del sistema ni supone rutas fijas del repo.
- Ningún script escribe fuera de `.uxyngraphar/trabajo/<id>/`, salvo el andamiaje (en el destino declarado, sin sobrescribir) o una ruta explícita de la persona.
- Sin integración continua: ni la instalación, ni la actualización, ni ningún sistema crean workflows ni archivos de CI (`.github/`, `.gitlab-ci.yml`, `.forgejo/`…) en el repo de destino. Todo se ejecuta en local y bajo pedido, así que instalar el kit en muchos repos no consume minutos de Actions.
- Nombres de archivo ASCII y sin espacios; Python solo con librería estándar.
- Copiar la carpeta a otro `.uxyngraphar/sistemas-de-gobernanza/` produce el mismo comportamiento.

`sistemas-de-gobernanza/_base/` guarda el núcleo de partida y, en `piezas/<pieza>/`, la semilla de cada pieza estándar (sus archivos y, si la pieza añade campos al manifiesto, un `manifiesto.json` con ellos). No es un sistema: el catálogo lo ignora, no se construye ni se instala. `crear` copia el núcleo y las piezas pedidas; `pieza <id> agregar|quitar <pieza>` añade o retira una pieza después.

## 3. Manifiesto `sistema.uxyn.json`

| Campo | Tipo | Regla |
|-------|------|-------|
| `manifiesto_formato` | entero | `1` |
| `id` | texto | kebab-case ASCII; igual al nombre de la carpeta; cumple `NOMENCLATURA.md` |
| `version` | texto | semver `X.Y.Z` |
| `titulo`, `descripcion` | texto | no vacíos; título = id en lenguaje natural (`NOMENCLATURA.md`) |
| `familia` | texto | `proceso`, `codigo`, `arquitectura`, `documentacion`, `seguridad`, `producto` o `plataforma` |
| `motor` | texto | `>=X.Y`; versión mínima del motor |
| `activacion` | lista | frases que activan el sistema: el `id`, el id con espacios y otras sin repetir ni contener las de otro sistema |
| `entrada` | texto | `readme.uxyn.md` |
| `verificaciones` | lista | `scripts/*.py` que el agente ejecuta antes de cerrar (la genérica: `scripts/uxyn/verificar.py`) |
| `fichas` | objeto | opcional; tipos de ficha (§3.1) |
| `ajustes` | objeto | opcional; valores por defecto que el proyecto puede sobrescribir en `ajustes.uxyn.json` |
| `permisos` | objeto | obligatorio; `{rutas: {protegidas, fuera_de_ia}, acciones: {agente, solo_persona}}`: globs relativos a `trabajo/<id>/` que la IA no edita (reglas `deny` de Claude) o no lee (`.cursorignore` y equivalentes), y acciones `scripts/….py [subcomando]` (§2.4). Los campos sueltos `protegidos` y `fuera_de_ia` no se aceptan |
| `al_activar_sistema` | texto | opcional; `scripts/… {id}` que el agente ejecuta al activar cualquier sistema (`{id}`: el activado) |
| `alcance` | objeto | `problemas`: lista no vacía de `{id, descripcion}` (ids kebab-case únicos); `fuera_de_alcance`: lista no vacía de `{tema, derivar_a}` (`derivar_a`: id de sistema o `null`) |
| `piezas` | lista | piezas estándar presentes (§2), sin repetir; puede estar vacía |
| `proceso` | lista | solo con la pieza `proceso`: fases en orden (kebab-case), una por `proceso/<fase>.md` |
| `andamiaje` | objeto | solo con la pieza `andamiaje`: `{variante: {descripcion, destino}}`; `destino` relativo a la raíz de la app, admite `{nombre}` |
| `extensiones` | objeto | opcional; `{ruta-de-primer-nivel: para qué sirve}` (una lista de nombres se acepta con aviso en el borrador) |
| `editor` | texto | opcional; kebab-case; quién publica el sistema en el servidor (por defecto `uxyngraphar`) |
| `idioma` | texto | opcional; código de dos letras (por defecto `es`) |
| `licencia` | texto | opcional; expresión SPDX o `propietaria` (por defecto `CC-BY-4.0`) |
| `etiquetas` | lista | opcional; hasta 12, kebab-case; ayudan a encontrarlo en el servidor |
| `repositorio` | texto | opcional; URL https de la fuente |

`fichas` exige la pieza `plantillas`.

### 3.1 Tipos de ficha

```json
"fichas": {
  "adr": {
    "carpeta": ".",
    "prefijo": "ADR",
    "plantilla": "plantillas/adr.md",
    "inicial": "propuesta",
    "estados": {"propuesta": "pendientes", "aceptada": "completadas", "rechazada": "canceladas"},
    "solo_humano": ["aceptada", "rechazada"]
  }
}
```

Con varios tipos, cada uno tiene su carpeta:

```json
"fichas": {
  "regla": {
    "carpeta": "reglas",
    "prefijo": "REG",
    "plantilla": "plantillas/regla.md",
    "inicial": "propuesta",
    "estados": {"propuesta": "propuestas", "activa": "activas", "retirada": "retiradas"},
    "solo_humano": ["activa", "retirada"]
  },
  "excepcion": {"carpeta": "excepciones", "prefijo": "EXC", "plantilla": "plantillas/excepcion.md", "inicial": "pendiente",
                "estados": {"pendiente": "pendientes", "aprobada": "aprobadas", "rechazada": "rechazadas"}}
}
```

Un tipo plano usa `status_validos` en lugar de `estados`:

```json
"ruta": {"carpeta": ".", "prefijo": "RUT", "plantilla": "plantillas/ruta.md", "inicial": "activa", "status_validos": ["activa", "reemplazada"]}
```

- `carpeta`: `.` (raíz del trabajo del sistema; solo si hay un único tipo) o un nombre kebab-case.
- Con `estados`: la ficha vive en `.uxyngraphar/trabajo/<id>/<carpeta>/<carpeta-de-estado>/<ficha>.md`; las carpetas de estado son kebab-case sin números (`pendientes`, `en-progreso`, `completadas`, `archivadas`, `canceladas`, `para-eliminar`) y el `status` debe corresponder a la carpeta.
- Con `status_validos` (plana): vive en cualquier subruta de `<carpeta>/`.
- `solo_humano`: status que solo una persona puede poner (el agente nunca los asigna). Los scripts lo exigen: `--humano` y además una terminal interactiva o `UXYNGRAPHAR_HUMANO=1` (nunca con `CI`); el agente no tiene ninguna de las dos.
- `espera_humano`: status en los que la ficha espera una decisión de una persona (los recoge `revision-humana`); por defecto, `inicial` si no está en `solo_humano`.
- `comandos`: `{status: "scripts/… {id} …"}` para los status que no se ponen con `fichas.py estado` (p. ej. `aprobada` → `scripts/ciclo.py aprobar {id} --humano`).
- `variantes`: `{nombre: "plantillas/….md"}` plantillas alternativas del tipo (`fichas.py nueva <tipo> --variante <nombre>`).
- Id de ficha nueva: `<PREFIJO>-<AAAAMMDD>-<slug>`.
- No son fichas: `indice.uxyn.md`, `readme.uxyn.md`, `RESUMEN.md`, `ESTADO.md`, lo que empieza por `_` y los `.md` con nombre en MAYÚSCULAS sin `id` en el frontmatter (índices, registros, matrices, informes). `CONTEXTO.md` con `id` sí lo es.
- Las plantillas usan `{{id}}`, `{{fecha}}`, `{{titulo}}`, `{{status}}`.

## 4. `integridad.uxyn.json`

```json
{"formato": 1, "algoritmo": "sha256", "sistema": "<id>", "version": "X.Y.Z", "archivos": {"<ruta>": "<sha256>"}}
```

Cubre todos los archivos del sistema salvo el propio `integridad.uxyn.json`, `__pycache__/` y `*.pyc`. `scripts/uxyn/verificar-integridad.py` informa de archivos alterados, faltantes y añadidos; cualquiera de ellos es un fallo y el agente se detiene.

### 4.1 Artefacto (lo que se publica en el servidor)

`<id>-<version>.zip` con una sola carpeta raíz `<id>/` que contiene el sistema construido (con `integridad.uxyn.json`).
Reproducible: fecha 1980-01-01, entradas en orden, permisos 0644 (0755 los `.py`). Quien lo recibe rechaza rutas
absolutas o con `..`, `\`, enlaces, nombres no ASCII o con espacios, más de una raíz, cifrado, más de 2000 archivos o
más de 50 MB descomprimido, y lo valida como construido. La sha256 del zip es la que publica el índice del servidor
y la que devuelve cada descarga (cabecera `X-Uxyn-Sha256`); el servidor aplica este mismo contrato (`system-artifact.ts`).

## 5. `flujo.uxyn.json`

```json
{"formato": 1, "modo": "manual", "leer_por_defecto": [], "trabajar_con": null, "secuencia": [], "conflictos": "preguntar", "preset": null}
```

Con uxyngraphar instalado, el agente **lee `indice.uxyn.md`, `flujo.uxyn.json` y los presets de `.uxyngraphar/flujos/` antes de editar código del proyecto**.

| Modo | Comportamiento del agente |
|------|---------------------------|
| `manual` | Si el pedido no nombra un sistema, **pregunta** qué sistema o preset usar (recomienda; no inventa). Solo continúa sin gobernanza si la persona lo autoriza de forma explícita en ese pedido. |
| `leer_por_defecto` | En cada pedido lee el `readme.uxyn.md` de `leer_por_defecto`; aplica solo los nombrados. Si el pedido pide trabajo sin nombrar ninguno, pregunta. |
| `trabajar_con` | Sistema base: aplica `trabajar_con` en cada pedido aunque no lo nombre, y además los que el pedido nombre; también lee `leer_por_defecto`. Se fija al instalar con `--base <id>`. |
| `secuencia` | Recorre `secuencia` en orden (cada sistema con su `readme.uxyn.md` y sus verificaciones); también lee `leer_por_defecto`. |

- **Prioridad:** un sistema nombrado en el pedido siempre se aplica, sea cual sea el modo; si no hay nombre, manda el flujo activo.
- `preset`: id del preset de `.uxyngraphar/flujos/` materializado en el activo, o `null` (informativo; lo escribe `flujo activar`).
- `conflictos: "preguntar"`: si dos sistemas activos se contradicen, el agente se detiene y pregunta.
- Todo id citado debe estar instalado.
- El agente **no escribe** `flujo.uxyn.json` ni `.uxyngraphar/flujos/`: lo hace la persona (CLI/panel).

### 5.1 Presets del proyecto

`.uxyngraphar/flujos/<id>.json` guarda varios flujos en el mismo repo (nombre, descripción, sistemas, `flujo` anidado). Comandos: `uxyngraphar flujo listar-presets`, `guardar-como NOMBRE`, `activar ID`, `borrar ID`. Activar copia el `flujo` del preset a `flujo.uxyn.json` y pone `preset`. Distinto de los **flujos guardados** de la casa (`~/.uxyngraphar/flujos/`, comando `flujos-guardados`), que son plantillas entre proyectos.

### 5.2 Flujos publicados

Un flujo guardado (`uxyngraphar flujos-guardados guardar`) se publica en el Mercado con `uxyngraphar flujos-guardados publicar <id>` si todos sus sistemas están publicados; viaja solo su nombre, descripción, sistemas (`editor/id`) y `flujo.uxyn.json`. Otros lo traen con `flujos-guardados traer <editor>/<flujo>` (trae también sus sistemas) y lo valoran con estrellas y comentarios, como los sistemas.

## 6. Activación

El agente activa un sistema cuando el pedido contiene «usa el sistema de gobernanza <frase>», «usa el sistema <frase>» o «sigue el protocolo <frase>», con `<frase>` en `activacion`, o cuando `flujo.uxyn.json` lo indica tras la entrada obligatoria. El bloque de entrada del README, generado desde el manifiesto, fija el orden:

1. `python3 .uxyngraphar/sistemas-de-gobernanza/<id>/scripts/uxyn/verificar-integridad.py` → si falla, detenerse y avisar.
2. Leer `sistema.uxyn.md`: si el pedido cae en «Fuera de alcance», decirlo y proponer el sistema indicado.
3. Memorias: leer `memorias.uxyn.md` y `scripts/uxyn/memorias.py listar`; aplicar las vigentes; proponer lo que valga la pena recordar con `memorias.py nueva` (nunca aprobar ni archivar).
4. Límites y permisos: leer `limites.uxyn.md` y `permisos.uxyn.md`; no ejecutar las acciones de «Solo una persona» ni tocar las rutas excluidas: detenerse y pedírselo a la persona.
5. Si hay `proceso`: recorrer las fases en orden; cada fase cita las skills que usa.
6. Si hay `skills`: leer cada `SKILL.md` cuando una fase la cite o el pedido encaje con su descripción.
7. Consultar `COMPONENTES.md`, `HERRAMIENTAS.md`, `referencia/` y `ejemplos/` cuando haga falta.
8. Si hay `andamiaje`: `scripts/uxyn/andamiar.py <variante> --nombre <n>` simula; `--aplicar` crea sin sobrescribir (también `uxyngraphar andamiar <id> …` desde el motor).
9. Escribir solo en `.uxyngraphar/trabajo/<id>/` y, en el código, solo lo que el pedido pida.
10. Ejecutar las `verificaciones` del manifiesto antes de terminar.

### 6.1 Protecciones

Cada instalación, actualización o desinstalación regenera, a partir de los sistemas instalados (`motor/protecciones.py`):

- `.claude/settings.json` → `permissions.deny`: `Edit`/`Write` sobre el núcleo inmutable (`.uxyngraphar/sistemas-de-gobernanza/**`, `flujo.uxyn.json`, `flujos/**`, `indice.uxyn.md`) y las `permisos.rutas.protegidas` de cada sistema; y `Bash` con `UXYNGRAPHAR_HUMANO`. Las reglas del proyecto se conservan.
- `.cursorignore` (y `.geminiignore`, `.aiexclude` si existen) → bloque entre marcas con las `permisos.rutas.fuera_de_ia`; el archivo se borra si queda vacío.

Sin sistemas instalados no queda ninguna regla propia.

## 7. Nomenclatura

Los nombres de los sistemas del kit (ids, títulos, familia, tipos, prefijos de 3 letras únicos, status, frases de activación, scripts y archivos) siguen `motor/docs/NOMENCLATURA.md`, con vocabulario y excepciones en `motor/common/config/nomenclatura.json`. `validar` y `crear` la comprueban; `uxyngraphar nomenclatura` lista los status heredados pendientes de pasar al vocabulario. La norma es del kit: no se aplica a los proyectos donde se instalan los sistemas.

## 8. Versionado

- Cada sistema tiene su semver: MAYOR si cambia la forma del trabajo (`fichas`, carpetas) o si quita una pieza o un problema del alcance; MENOR si añade una pieza, una fase, una skill, reglas o guías; PARCHE si corrige.
- Cada cambio de versión se anota en `CHANGELOG.md` (pieza `cambios`).
- Actualizar reemplaza `.uxyngraphar/sistemas-de-gobernanza/<id>/` completo; nunca toca `.uxyngraphar/trabajo/`.
- Un cambio MAYOR que exija mover trabajo lo hace el motor con respaldo, nunca el sistema.

## 9. `verificar --formato json`

`uxyngraphar verificar --repo RUTA --formato json [--trabajos N] [--segundos S]` escribe un único objeto JSON, estable dentro del formato 1:

```json
{"formato": 1, "repo": "/ruta/absoluta", "codigo": 0,
 "resultados": [{"sistema": "rutas-de-api", "verificacion": "scripts/uxyn/verificar-fichas.py", "codigo": 0, "salida": "…"}]}
```

- `resultados`: una entrada por verificación de cada sistema instalado, en el orden de los sistemas y de su manifiesto (también con `--trabajos` > 1).
- `codigo` de cada verificación: el de su proceso; 124 si agotó `--segundos`.
- `codigo` total, que es también el código de salida: **0** todo bien, **1** alguna verificación encontró problemas, **2** alguna no se pudo ejecutar (agotó el tiempo, la mató una señal o terminó con un traceback).

La integración opcional en CI (`.github/workflows/uxyngraphar-verificar.yml`) y el gancho `pre-commit` se añaden y se quitan desde el panel o con `uxyngraphar integracion agregar|quitar workflow|precommit`; nunca se instalan por defecto y `retirar` los quita. Solo se tocan archivos con la marca `uxyngraphar-integracion`.

