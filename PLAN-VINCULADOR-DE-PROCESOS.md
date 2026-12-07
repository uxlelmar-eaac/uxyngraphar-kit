# Plan: vinculador de procesos, sistema planificador y conjunto base (`kit-base`)

**Estado:** fases A–E y flujos guardados (`kit-base-esencial`, `kit-base`) completados y validados (`--implementado`, 0 errores); fases F–G listas a espera de confirmación explícita de la persona (frases MCP de instalación/flujo en `.uxyngraphar/` y publicación en el Mercado).  
**Versión base auditada:** motor `1.9.7` (últimos ADRs: [`ADR-0016`](./uxyngraphar-kit-backend/motor/docs/ADR-0016-kit-agentes-y-nucleo.md) y [`ADR-0017`](./uxyngraphar-kit-backend/motor/docs/ADR-0017-code-english-i18n.md)).  
**Alcance:** [`uxyngraphar-kit`](.) y catálogo de sistemas del autor.  
**Antepasado analizado:** pack documental v1.1.0 de `uxconstructar-frontend/docs` (`../../uxconstructar/uxconstructar-frontend/docs`: `PROTOCOLO.md`, `AGENTES.md`, `REGLAS.md`, `00-nucleo/*`, `05-instrucciones/_PLANTILLA.md`, `10-guias/ciclo-integral-actos.md`, `35-herramientas/autorizadas/decisiones-pendientes.md`, `ESTADO.md`, `scripts/validar-documentacion.sh`).  
**Este documento:** fija (1) la esencia extraída del antepasado, (2) el contrato completo del sistema fundamental `vinculador-de-procesos`, (3) el contrato completo del sistema planificador `planes-de-implementacion` (diseñado para continuidad entre sesiones y separación *modelo superior planifica → modelo ligero ejecuta*), y (4) la arquitectura del conjunto base (`kit-base`) como preset de proyecto y flujo publicable. **No implementa** todavía sistemas ni modifica `.uxyngraphar/`; la ejecución ocurre tras `INS-*` aprobada (fases A–H).

---

## 0. Lectura obligatoria antes de implementar

Antes de tocar el catálogo o el dogfood del kit, el agente que ejecute las fases A–H debe:

1. Leer [`AGENTS.md`](./AGENTS.md) y [`uxyngraphar-kit-backend/locales/es/docs/AGENTES.md`](./uxyngraphar-kit-backend/locales/es/docs/AGENTES.md).
2. Leer `.uxyngraphar/flujo.uxyn.json` e `.uxyngraphar/indice.uxyn.md`.
3. Seguir [`uxyngraphar-kit-backend/motor/docs/GUIA-PARA-AGENTES.md`](./uxyngraphar-kit-backend/motor/docs/GUIA-PARA-AGENTES.md): **siempre con el generador** (`uxyngraphar generar …` o `crear`), nunca copiando `_base/` ni otro sistema a mano.
4. Cumplir [`ESPECIFICACION.md`](./uxyngraphar-kit-backend/motor/docs/ESPECIFICACION.md) (§2.6 compuerta `--implementado`, §5–6 `flujo.uxyn.json` y activación), [`NOMENCLATURA.md`](./uxyngraphar-kit-backend/motor/docs/NOMENCLATURA.md), [`GUIA-DE-SISTEMAS.md`](./uxyngraphar-kit-backend/motor/docs/GUIA-DE-SISTEMAS.md) y [`CALIDAD-DE-SKILLS.md`](./uxyngraphar-kit-backend/motor/docs/CALIDAD-DE-SKILLS.md).
5. Respetar las seis fronteras congeladas `1.x` de [`ADR-0017-code-english-i18n.md`](./uxyngraphar-kit-backend/motor/docs/ADR-0017-code-english-i18n.md) §4 (protocolo v1, sellos `*.uxyn.*`, `manifiesto_formato == 1`, `_base/scripts/uxyn/`).

**Nota de catálogo:** dentro de `uxyngraphar-kit`, [`uxyngraphar-kit-backend/governance-systems/`](./uxyngraphar-kit-backend/governance-systems) contiene únicamente `_base/` (el protocolo). Los 27 sistemas de gobernanza ya creados residen en el catálogo de autor (`MI SISTEMAS/` / `carpeta_catalogo_autor` en `catalog.py`). Los sistemas nuevos (`vinculador-de-procesos` y `planes-de-implementacion`) se generan en el catálogo de autor vía motor, nunca copiando archivos a `.uxyngraphar/sistemas-de-gobernanza/`.

---

## 1. Esencia extraída del antepasado (los 7 pilares) + 8.º pilar de planificación multi-modelo

En `uxconstructar-frontend/docs` no existía un módulo literal llamado «vinculador». Lo que permitía **contextualizar siempre a una IA sin que perdiera foco ni quemara tokens** era un **sistema operativo documental** sostenido por siete pilares interconectados, a los que ahora sumamos un **octavo pilar nativo del kit** (planificación estricta para continuidad y ejecución multi-modelo):

### Pilar 1 — Sistema vinculante: grafo de enrutamiento de actos (`ciclo-vinculante.md`, R-11, R-15)
- **Qué resolvía:** impedía «actos sueltos». Cada pedido humano entraba por una única puerta, se clasificaba en un `acto` explícito y se enrutaba a su destino exacto, exigiendo `vinculos_entrada` al nacer y `vinculos_salida` al cerrar.
- **Cómo evoluciona en el kit → `vinculador-de-procesos` (NUEVO):** el antepasado tenía un pack monolítico fijo (`00`–`90`). En `uxyngraphar` cada repo instala un subconjunto distinto de sistemas. Por eso el vinculador evoluciona a **vinculación dinámica en dos capas**:
  1. **Capa 1 (por `acto`):** elige el proceso/destino principal entre los sistemas realmente instalados en `.uxyngraphar/indice.uxyn.md` (o declara excepción / fallback explícito).
  2. **Capa 2 (por momento del ciclo):** conecta el resto de sistemas instalados (contexto de dominio, disciplina de código, cierre y salud) al **momento exacto** en que aplican, sin obligar a la IA a leer 10+ sistemas al inicio de cada sesión.

### Pilar 2 — Sistema de instrucciones como contrato cerrado (`05-instrucciones/`, `estrategia-instrucciones.md`, `eficiencia-ia.md`, R-03, R-06, R-07)
- **Qué resolvía:** toda modificación nacía en una instrucción `awaiting_approval` que funcionaba como **contrato cerrado de lectura y escritura** (`lectura_minima`, `anclas_codigo`, presupuesto máximo de docs/archivos/tokens, plan y alcance excluido). Sin aprobación humana (`approved`) → **cero ediciones**.
- **Cómo vive en el kit → `instrucciones-aprobadas` (YA EXISTE, evolución menor `1.1.0 → 1.2.0`):** ya implementa el ciclo `propuesta → aprobada → hecha`, `ciclo.py contexto`, `ajustes.uxyn.json` (`max_docs: 8`, `max_archivos_codigo: 5`, `max_tokens_contexto: 12000`) y `ESTADO.md`. **Brecha detectada:** su plantilla actual aún no incluye `acto`, `plan_id`, `vinculos_entrada` ni `vinculos_salida`, ni `verificar-ciclo.py` los comprueba. Se propone añadirlos en `1.2.0` (fase E).

### Pilar 3 — Excepciones controladas: herramientas autorizadas (`35-herramientas/`, R-08)
- **Qué resolvía:** evitaba burocracia en tareas repetibles. Si existía ficha autorizada (`status: authorized`) y el pedido encajaba en su `alcance_permitido`, la IA ejecutaba la excepción leyendo solo la ficha y sus anclas. La IA podía proponer, pero **nunca** ejecutar propuestas ni escribir en `autorizadas/`.
- **Cómo vive en el kit → `herramientas-autorizadas` (YA EXISTE):** fichas `HER-*` (`vigente` / `retirada`) y propuestas `PRO-*` (`propuesta` / `en-evaluacion`).

### Pilar 4 *(propuesta fundamental)* — Contexto de dominio acotado + orientación de sesión (`25-areas/<id>/CONTEXTO.md`, `ESTADO.md`, R-04)
- **Qué resolvía:** el antepasado nunca capacitaba a la IA volcando `docs/` ni el árbol de código. Cada dominio tenía un `CONTEXTO.md` corto (60–120 líneas) con propósito, fronteras, mapa de lectura y código ancla; y `ESTADO.md` daba orientación en 1 solo archivo al iniciar sesión.
- **Cómo vive en el kit → `mapa-de-modulos` (YA EXISTE en catálogo, fichas `ARE-*` con detección de ciclos) + `ESTADO.md` (en `instrucciones-aprobadas`) + Memorias del núcleo (`scripts/uxyn/memorias.py`).**

### Pilar 5 — Separación estricta de colas de cierre y anti-desvío (`45-mejoras-propuestas/` vs `46-evolucion-documentacion/`, R-09, R-10, R-14, R-18)
- **Qué resolvía:** separaba con muro infranqueable deuda/bugs del producto fuera de alcance (cola 45, ≤3 por tarea, nunca arreglar «de paso») frente a carencias del propio sistema de gobernanza (cola 46, ≤2 por tarea, nunca parchear el sistema instalado).
- **Cómo vive en el kit → `deuda-y-mejoras` (`MEJ-*`) + `evolucion-del-sistema` (`EVO-*`, `MATRIZ-COBERTURA.md`) + `scripts/uxyn/mejoras.py` (`PMS-*`).**

### Pilar 6 *(propuesta fundamental)* — Clarificación previa, puerta humana única e integridad de estado real (`decisiones-pendientes`, R-13, R-16, R-17)
- **Qué resolvía:** consolidaba decisiones pendientes en una sola bandeja y aplicaba el **principio R-16** (*«Estado inicial = estado real de la decisión»*: prohibida la combinación *«efecto ya aplicado + ficha pendiente»*).
- **Cómo vive en el kit → `preguntas-de-clarificacion` (`PRE-*`) + `revision-humana` (`REVISION.md`) + regla R-16 explícita en `limites.uxyn.md` del vinculador y del planificador.**

### Pilar 7 *(propuesta fundamental)* — Jerarquía normativa, promoción de verdad, espejo solo-escritura y verificación mecánica sin IA (`PROTOCOLO.md`, `40-auditorias`, `50-sistema-integral`, `validar-documentacion.sh`, R-01, R-05)
- **Qué resolvía:** precedencia explícita ante contradicciones, promoción obligatoria de auditorías (R-05), espejo 1:1 con lectura = 0 por defecto y escritura incremental al cerrar, y scripts deterministas en local/CI (`STRICT_VINCULOS`, `STRICT_PRESUPUESTO`).
- **Cómo vive en el kit → jerarquía normativa en `vinculador-de-procesos` + `documentacion-espejo` + `decisiones-de-arquitectura` + `auditorias-tecnicas` + `verificaciones-vivas` + `uxyngraphar verificar` + `scripts/verificar-vinculos.py` + `scripts/verificar-planes.py`.**

### Pilar 8 *(evolución nativa del kit)* — Planificación estricta, continuidad entre sesiones y separación *modelo superior → modelo ligero*
- **Qué resuelve (el hueco que ni el antepasado ni `instrucciones-aprobadas` cubren solos):** una instrucción `INS-*` es ideal para una tarea acotada (≤5 archivos, una sola sesión), pero cuando una iniciativa abarca múltiples fases, varios módulos o varias sesiones:
  - Si un modelo sencillo intenta diseñar e implementar a la vez, comete errores arquitectónicos o pierde coherencia.
  - Si se cambia de sesión o de agente a mitad de camino, el contexto se fragmenta y el siguiente agente reexplora el repo o rehace trabajo.
  - Usar siempre el modelo más costoso para cada edición mecánica desperdicia presupuesto.
- **Cómo vive en el kit → `planes-de-implementacion` («sistema planificador», NUEVO, prefijo `PLN`):** permite que un **modelo superior** (o una sesión de diseño dedicada) produzca un plan técnico **estricto, meticuloso, verificado contra el código real y descompuesto en pasos atómicos con criterios binarios y verificación determinista**, de forma que **cualquier IA (incluido un modelo más sencillo y económico)** pueda retomar exactamente en el paso activo y ejecutar lote por lote sin adivinar decisiones de diseño, escalando al planificador solo si detecta un desvío real.

---

## 2. Mapa antepasado → kit uxyngraphar

| Antepasado (`uxconstructar-frontend/docs`) | Equivalente en `uxyngraphar` | Estado real hoy | Notas de adaptación |
|---|---|---|---|
| `00-nucleo/ciclo-vinculante.md` + R-11/R-15 | **`vinculador-de-procesos`** | **Por crear** (fase B) | Enrutador dinámico en 2 capas (actos + momentos transversales) |
| *(evolución nativa multi-sesión / multi-modelo)* | **`planes-de-implementacion`** *(sistema planificador)* | **Por crear** (fase D) | Planes estrictos `PLN-*` con pasos atómicos, handoff y lotes `INS-*` |
| `AGENTES.md` / `REGLAS.md` | [`AGENTS.md`](./AGENTS.md) + bloque `<!-- uxyngraphar:inicio -->` | Instalado (motor) | Generado por el motor; el vinculador entra vía `flujo.uxyn.json` (`trabajar_con`) |
| `05-instrucciones/` + `eficiencia-ia.md` + `estrategia-instrucciones.md` | `instrucciones-aprobadas` (`INS-*`) | Instalado en dogfood (`1.1.0`) | Evolución menor `1.2.0`: añadir `acto`, `plan_id`, `vinculos_entrada`, `vinculos_salida` |
| `35-herramientas/` (`autorizadas/` + `propuestas/`) | `herramientas-autorizadas` (`HER-*`, `PRO-*`) | Instalado en dogfood (`1.0.0`) | Status ES: `vigente`, `retirada`, `propuesta`, `en-evaluacion` |
| `25-areas/<id>/CONTEXTO.md` (R-04) | `mapa-de-modulos` (`ARE-*`) | Existe en catálogo; no en dogfood | Contexto funcional por área + mapa de lectura + `depends_on` sin ciclos |
| `ESTADO.md` | `ESTADO.md` en `trabajo/instrucciones-aprobadas/` + memorias `MEM-*` | Instalado | Orientación de sesión (1 archivo) + decisiones estables del proyecto |
| `45-mejoras-propuestas/` (R-09) | `deuda-y-mejoras` (`MEJ-*`) | Existe en catálogo; no en dogfood | Deuda y bugs fuera de alcance (≤3/tarea) |
| `46-evolucion-documentacion/` (R-10, R-14, R-18) | `evolucion-del-sistema` (`EVO-*`) + `scripts/uxyn/mejoras.py` (`PMS-*`) | Existe en catálogo; no en dogfood | Solo carencias de sistemas/protocolo; nunca docs del producto |
| `decisiones-pendientes` (`scripts/decisiones/`) + R-13 | `revision-humana` (`REVISION.md`) | Existe en catálogo; no en dogfood | Consolida `espera_humano` de todos los sistemas instalados (incluyendo `PLN-*`) |
| *(evolución propia del kit)* | `preguntas-de-clarificacion` (`PRE-*`) | Existe en catálogo; no en dogfood | Resuelve ambigüedades antes de planificar o redactar instrucción |
| `20-decisiones/` (ADR) | `decisiones-de-arquitectura` (`ADR-*`) | Existe en catálogo; no en dogfood | Decisiones caras de revertir (status `aceptada`) |
| `40-auditorias/` (R-05) | `auditorias-tecnicas` (`AUD-*`) | Existe en catálogo; no en dogfood | Investigaciones acotadas con promoción obligatoria |
| `50-sistema-integral/` | `documentacion-espejo` | Instalado en dogfood (`1.0.0`) | Lectura = 0 por defecto; escritura incremental al cerrar |
| `30-manuales/` | `manuales-operativos` (`MAN-*`) | Existe en catálogo; no en dogfood | Solo para acto `operar` |
| `scripts/validar-documentacion.sh` | `uxyngraphar verificar` + `verificaciones-vivas` + verificadores propios | Motor + catálogo + por crear | Validación determinista sin IA (`verificar-vinculos.py`, `verificar-planes.py`) |
| Taxonomía `00`–`90` + R-17 (`01-pendientes/YYYY-MM-DD/`) | Protocolo v1: `.uxyngraphar/sistemas-de-gobernanza/` + `trabajo/<id>/<estado>/` | Motor v1 | Sin prefijos numéricos ni carpetas por fecha (la fecha va en `<PREFIJO>-AAAAMMDD-<slug>`) |
| Status EN (`awaiting_approval`, `approved`, `done`, `authorized`) | Vocabulario ES (`NOMENCLATURA.md`: `propuesta`, `aprobada`, `hecha`, `vigente`) | Motor v1 (`nomenclatura.json`) | Sin status heredados en inglés en sistemas nuevos |

---

## 3. Decisiones arquitectónicas fijadas

1. **Dos sistemas nuevos en el conjunto base (ambos `familia: "proceso"`, protocolo v1, `motor: ">=1.0,<2"`):**
   - **`vinculador-de-procesos`** («Vinculador de procesos») · `fichas: {}` · `activacion: ["vinculador-de-procesos", "vinculador de procesos", "ciclo vinculante", "enrutador de actos"]`.
   - **`planes-de-implementacion`** («Planes de implementación») · `fichas.plan` (prefijo `PLN`, libre en todo el catálogo) · `activacion: ["planes-de-implementacion", "planes de implementacion", "sistema planificador", "planificador de tareas", "continuar plan"]`.
     - *Nota de nomenclatura:* se propone el id `planes-de-implementacion` porque [`NOMENCLATURA.md`](./uxyngraphar-kit-backend/motor/docs/NOMENCLATURA.md) §1 pide que el id empiece por el **objeto gobernado en plural** («describe qué se gobierna, no la herramienta»), conservando `"sistema planificador"` como frase de activación directa. (Si en fase A la persona prefiere el id literal `sistema-planificador`, también supera el validador técnico `naming.py` sin errores.)
2. **Separación nítida de responsabilidades (prueba de especialización, `GUIA-DE-SISTEMAS.md` §2):**
   - `vinculador-de-procesos`: **clasifica, enruta, acota contexto y exige cierre vinculado** (nunca planifica ni implementa).
   - `planes-de-implementacion`: **diseña planos meticulosos paso a paso, gestiona el puntero de continuidad (`paso_actual`) y produce paquetes mínimos de handoff** para modelos más sencillos (nunca autoriza ediciones por sí solo si `instrucciones-aprobadas` está instalado, ni ejecuta cambios fuera del plan).
   - `instrucciones-aprobadas`: **autoriza y acota la ejecución** de cada tarea o lote (≤5 archivos) y mide tokens reales.
3. **Colocación correcta en `flujo.uxyn.json`:**
   - El preset `kit-base` usa **`"modo": "trabajar_con"`** con **`"trabajar_con": "vinculador-de-procesos"`** y `"secuencia": []`.
   - *Por qué:* en `ESPECIFICACION.md` §5, `modo: "secuencia"` fuerza a recorrer todos los sistemas listados en cada pedido (rompiendo el presupuesto de tokens). Con `modo: "trabajar_con"`, el agente activa **solo** `vinculador-de-procesos` al entrar (costo = 1 sistema) y este enruta dinámicamente solo a los sistemas necesarios para ese `acto` y momento.
4. **Regla de vínculo (R-11/R-15):** ningún acto queda suelto. Todo pedido termina en instrucción aprobada (`INS-*`), plan aprobado (`PLN-*` que deriva lotes `INS-*`), herramienta autorizada vigente (`HER-*`), sistema especializado (`PRE-*`, `AUD-*`, `REVISION.md`, `ADR-*`) o excepción documentada (`consultar`, errata trivial, actualizar instrucción aprobada a petición explícita).
5. **Regla de estado real (R-16):** prohibida la combinación *«efecto aplicado + ficha pendiente»* tanto en `INS-*` como en `PLN-*` y en cualquier paso del plan.
6. **Distribución como conjunto reutilizable (`flujos-guardados`):** además del preset local `.uxyngraphar/flujos/kit-base.json`, los conjuntos `kit-base-esencial` y `kit-base` se publican con `uxyngraphar flujos-guardados publicar` para que cualquier repo los adopte en un solo comando (`uxyngraphar flujos-guardados traer`).

```mermaid
flowchart TD
  P[Pedido humano] --> V["vinculador-de-procesos (modo: trabajar_con)"]
  V --> C1{"Capa 1: Clasificar acto"}

  C1 -->|consultar - solo lectura| R0["Lectura minima: ESTADO + area (sin editar)"]
  C1 -->|usar-herramienta| HA["herramientas-autorizadas (HER vigente)"]
  C1 -->|revisar-pendientes| RH["revision-humana (REVISION.md)"]
  C1 -->|crear-sistema| SDG["sistemas-de-gobernanza-nuevos (SDG rondas + --implementado)"]
  C1 -->|auditar| AT["auditorias-tecnicas / verificaciones-vivas"]
  C1 -->|operar| MO["manuales-operativos + HER o INS"]
  C1 -->|planificar o cambio complejo >5 archivos / multi-sesion| PRE1{"¿Decision abierta?"}
  C1 -->|crear / editar / corregir acotado <=5 archivos| PRE2{"¿Decision abierta?"}
  C1 -->|continuar-plan| PLN_CONT["planes-de-implementacion (siguiente paso_actual)"]

  PRE1 -->|si| PC1["preguntas-de-clarificacion (PRE)"] --> PLN["planes-de-implementacion (PLN - modelo superior)"]
  PRE1 -->|no| PLN
  PLN --> PLN_CONT
  PLN_CONT -->|"derivar lote (modelo ligero/estandar)"| IA["instrucciones-aprobadas (INS por lote)"]

  PRE2 -->|si| PC2["preguntas-de-clarificacion (PRE)"] --> IA
  PRE2 -->|no| IA

  IA --> CTX["Capa 2 - Contexto: mapa-de-modulos + ADR + rutas/contratos"]
  CTX --> IMP["Capa 2 - Disciplina al implementar: arquitectura, reglas, calidad, idiomas, secretos"]
  IMP -->|"desvio o bloqueo"| ESC["Escalar al planificador (PLN bloquear)"]
  IMP -->|"paso verificado"| CLS["Capa 2 - Cierre vinculado"]

  HA --> CLS
  AT -->|promocion R-05| CLS

  CLS --> DE["documentacion-espejo (espejo_actualizar)"]
  CLS --> DYM["deuda-y-mejoras (MEJ <= 3)"]
  CLS --> EDS["evolucion-del-sistema (EVO <= 2 / PMS)"]
  CLS --> CMT["mensajes-de-commit + ESTADO.md + vinculos_salida + avanzar PLN"]
  DYM --> RH
  EDS --> RH
  PLN -.->|aprobacion| RH
```

---

## 4. Contrato completo del sistema `vinculador-de-procesos`

Diseñado para superar la compuerta **`uxyngraphar validar vinculador-de-procesos --implementado`** (`ESPECIFICACION.md` §2.6) y la prueba de especialización (`GUIA-DE-SISTEMAS.md` §2).

### 4.1 Problemas que cubre (`alcance.problemas`, 5 síntomas)

| Id | Descripción (síntoma) |
|---|---|
| `actos-sin-enrutar` | Pedidos ejecutados sin clasificar el acto ni pasar por instrucción aprobada, plan, herramienta autorizada, sistema especializado o excepción documentada. |
| `contexto-sin-acotar` | Al empezar una tarea el agente lee el índice entero, abre todos los sistemas instalados o explora el repositorio sin declarar el contexto mínimo. |
| `sistemas-desconectados` | Proyecto con varios sistemas instalados que se ignoran entre sí o se solapan al implementar y cerrar porque nadie coordina cuándo entra cada uno. |
| `cierre-sin-vinculos` | Tareas cerradas sin `vinculos_salida`, sin sincronizar espejo ni registrar deuda o evolución detectada fuera de alcance. |
| `estado-desfasado-de-la-realidad` | Cambios ya aplicados en código o documentación cuyas fichas permanecen pendientes de aprobación o sin trazabilidad de quién decidió (violación de R-16). |

### 4.2 Fuera de alcance (`alcance.fuera_de_alcance`)

| Tema | `derivar_a` |
|---|---|
| Diseñar planes técnicos meticulosos paso a paso, handoff multi-modelo y continuidad multi-sesión | `planes-de-implementacion` |
| Redactar, aprobar, medir presupuesto e implementar una instrucción acotada con anclas | `instrucciones-aprobadas` |
| Autorizar, proponer o ejecutar procedimientos repetibles sin instrucción nueva | `herramientas-autorizadas` |
| Formular preguntas y registrar decisiones previas de la persona | `preguntas-de-clarificacion` |
| Reunir y aplicar decisiones pendientes de todos los sistemas instalados | `revision-humana` |
| Mantener el mapa de áreas funcionales, fronteras y dependencias del código | `mapa-de-modulos` |
| Registrar y gestionar deuda técnica o bugs fuera de alcance | `deuda-y-mejoras` |
| Registrar y exportar carencias de los sistemas de gobernanza | `evolucion-del-sistema` |
| Documentar decisiones arquitectónicas caras de revertir (ADR) | `decisiones-de-arquitectura` |
| Investigar causas técnicas con hallazgos y promociones | `auditorias-tecnicas` |
| Mantener fichas espejo 1:1 del código | `documentacion-espejo` |
| Contrastar documentación viva contra el código | `verificaciones-vivas` |
| Ejecutar runbooks o procedimientos de operación | `manuales-operativos` |
| Entrevistar, especificar y materializar un nuevo sistema de gobernanza v1 (`SDG-*`) | `sistemas-de-gobernanza-nuevos` |
| Cambiar `flujo.uxyn.json` o instalar/actualizar sistemas en el repositorio | `null` |

### 4.3 Modelo de vinculación en dos capas (`referencia/tabla-enrutadora.md`)

> **Regla de portabilidad (`ESPECIFICACION.md` §2.6):** en `proceso/` y `skills/` se citan otros sistemas **solo por id lógico** y se consulta `.uxyngraphar/indice.uxyn.md`; nunca se escriben rutas `sistemas-de-gobernanza/<otro>/` fuera de `referencia/` o `ejemplos/`.

#### Capa 1 — Enrutamiento por `acto` (proceso principal)

| `acto` | Cuándo aplica | Destino principal | Si no está instalado (fallback) | Lectura inicial orientativa | Salida / cierre obligatorio |
|---|---|---|---|---|---|
| `consultar` | Pregunta de solo lectura sin cambios | Excepción documentada (sin editar) | — | `ESTADO.md` + 1 área de `mapa-de-modulos` si se nombra | Respuesta con citas `ruta:línea`; cero ediciones |
| `usar-herramienta` | Encaja en una ficha `HER-*` vigente | `herramientas-autorizadas` | Tratar como `editar` / `operar` | Solo la ficha `HER-*` (≤2 docs) + sus anclas | Resultado según ficha; si no existe, proponer `PRO-*` |
| `planificar` | Iniciativa compleja (>5 archivos, multi-módulo, multi-sesión, o delegación a modelo más sencillo) | `planes-de-implementacion` (precedida de `preguntas-de-clarificacion` si hay decisiones abiertas) | Fraccionar en varias `INS-*` encadenadas con `fraccion_de` / `depende_de` | `ESTADO.md` + `mapa-de-modulos` + ADRs + código real a anclar | Ficha `PLN-*` verificada + aprobación humana antes de ejecutar |
| `continuar-plan` | Retomar un plan `PLN-*` en curso (misma o nueva sesión, modelo ligero o estándar) | `planes-de-implementacion` (`planificador.py siguiente`) → lote en `instrucciones-aprobadas` | Leer la última `INS-*` en curso y `ESTADO.md` | **Solo** invariantes + `paso_actual` + `INS-*` del lote | Avance registrado en `PLN-*` + cierre del lote con vínculos |
| `crear` | Funcionalidad o artefacto nuevo acotado (≤5 archivos) | `instrucciones-aprobadas` (si excede presupuesto o es multi-sesión → escalar primero a `planificar`) | Proponer plan y pedir aprobación explícita en chat | `ESTADO.md` + `lectura_minima` + área en `mapa-de-modulos` | `vinculos_salida`, espejo, `MEJ` ≤3, `EVO` ≤2 |
| `editar` | Cambiar comportamiento existente acotado | `instrucciones-aprobadas` (o `planificar` si multi-módulo/lote) | Idem | Idem | Idem |
| `corregir` | Arreglar un defecto conocido | `instrucciones-aprobadas` (+ `auditorias-tecnicas` si causa desconocida) | Idem | Idem + auditoría activa si existe | Fix acotado + `MEJ` si surge deuda externa |
| `mejorar-docs` | Solo documentación (sin tocar código) | `instrucciones-aprobadas` (variante `solo-docs`) | Plan breve + aprobación humana | Solo documentos citados (0 archivos de código) | Docs actualizadas + `EVO` si es gap del sistema |
| `auditar` | Investigar causa, evaluar módulo o contrastar docs vs código | `auditorias-tecnicas` o `verificaciones-vivas` | Informe de solo lectura sin editar código | Alcance + área citada | Hallazgos con evidencia + promociones (R-05) |
| `adoptar` | Incorporar gobernanza o crear mapa inicial en un repo | `planes-de-implementacion` (si es multi-fase) o `instrucciones-aprobadas` (variante `adopcion`) | Secuencia acordada con la persona | Guías de adopción + índice | Áreas, ajustes, `MATRIZ-COBERTURA.md`, `EVO` si gaps |
| `operar` | Despliegue, migración operativa o incidente | `manuales-operativos` + `herramientas-autorizadas` o `instrucciones-aprobadas` | Confirmar runbook con la persona | Solo el manual citado | Evidencia operativa + actualización del manual si cambió |
| `revisar-pendientes` | Decidir fichas abiertas en uno o varios sistemas | `revision-humana` | Listar pendientes del sistema pedido | `REVISION.md` / resumen de pendientes | Decisiones aplicadas vía comandos de cada sistema dueño |
| `crear-sistema` | Diseñar e implementar un nuevo sistema de gobernanza v1 | `sistemas-de-gobernanza-nuevos` | Entrevista acotada (≤5 preguntas) + `uxyngraphar crear` / `--implementado` | `ajustes.uxyn.json` + catálogo + `protocolo-v1.md` | Ficha `SDG-*` cerrada + sistema validado (`--implementado`, 0 errores) |

#### Capa 2 — Activación transversal por momento (vinculación con todos los sistemas instalados)

| Momento del ciclo | Familias / sistemas instalados que se vinculan | Regla de presupuesto |
|---|---|---|
| **0. Orientación** | `ESTADO.md` (`instrucciones-aprobadas`), `PLANES.md` (si hay planes activos), memorias vigentes (`memorias.py listar --vigentes`) | Máx. 1–2 archivos de orientación + memorias vigentes; nunca historial ni archivo |
| **1. Clarificar y ubicar** | `preguntas-de-clarificacion`, `mapa-de-modulos`, `decisiones-de-arquitectura`, `rutas-de-api`, `paginas-de-interfaz`, `contratos-entre-repositorios` | Solo las fichas del área o contrato tocado por el pedido |
| **2. Planificar y autorizar** | `planes-de-implementacion` (para trabajo complejo/multi-sesión) y/o `instrucciones-aprobadas` (lote/tarea acotada), o `herramientas-autorizadas` (excepción) | Presupuesto duro en `ajustes.uxyn.json` del destino (`max_docs`, `max_archivos_codigo`, `max_tokens_contexto`, `max_archivos_por_paso`) |
| **3. Implementar (disciplina sobre el código tocado)** | Sistemas instalados de familia `codigo`, `arquitectura` y `seguridad`: `arquitectura-monolitica-por-capas`, `reglas-del-proyecto`, `calidad-de-codigo`, `idiomas-del-codigo`, `secretos-y-credenciales`, `pautas-de-accesibilidad`, `licencias-de-terceros` | Se aplican y ejecutan sus `verificaciones` sobre el código tocado; no abren áreas ajenas |
| **4. Cerrar con vínculos** | `documentacion-espejo` (solo escritura incremental), `deuda-y-mejoras` (≤3), `evolucion-del-sistema` (≤2), `mensajes-de-commit`, `planificador.py avanzar` (si viene de `PLN-*`), regeneración de `ESTADO.md` | Lectura de colas y espejo = 0 por defecto; escritura obligatoria según `vinculos_salida` |
| **5. Salud periódica (bajo demanda)** | `revision-humana`, `verificaciones-vivas`, `auditorias-tecnicas`, `documentos-archivados` | Solo cuando el pedido sea de revisión, auditoría o mantenimiento |

### 4.4 Jerarquía normativa ante conflictos (`referencia/jerarquia-normativa.md`)

1. **Instrucción `aprobada` vigente** (contrato del lote actual) o **ficha `HER-*` `vigente`** (dentro de su alcance cerrado).
2. **Plan `PLN-*` aprobado / `en-curso`** (invariantes y pasos verificados del plan del que nace la instrucción).
3. **Núcleo inmutable, `limites.uxyn.md` y `permisos.uxyn.md`** de los sistemas activos (acciones `solo_persona`, rutas protegidas).
4. **Memorias vigentes aprobadas por la persona** (`trabajo/<id>/memorias/`) y **`ajustes.uxyn.json`** del proyecto.
5. **ADR `aceptada` del dominio** (`decisiones-de-arquitectura`) sobre pautas generales.
6. **Procesos, referencias, guías y plantillas** del sistema correspondiente.

**Regla de detención:** si dos sistemas activos del **mismo rango** se contradicen (o un paso de `PLN-*` entra en conflicto con el código real o una regla de disciplina), el agente **se detiene y pregunta** (cumpliendo `conflictos: "preguntar"`).

### 4.5 Piezas, proceso, skills y herramientas de `vinculador-de-procesos`

- **Piezas:** `["proceso", "skills", "componentes", "herramientas", "referencia", "ejemplos", "pruebas", "cambios"]` (`fichas: {}`; documento vivo opcional `MAPA-DE-VINCULOS.md` en `trabajo/vinculador-de-procesos/`).
- **Fases del `proceso` (5 fases, ≥3 pasos cada una):**
  1. `clasificar-acto` — comprobar primero `usar-herramienta`, `consultar` o `continuar-plan`; asignar `acto` canónico; detectar si el tamaño/complejidad exige escalar a `planificar`.
  2. `enrutar-sistemas` — consultar `indice.uxyn.md` (o `vinculador.py ruta`), elegir destino de Capa 1 y sistemas transversales de Capa 2, con fallbacks explícitos.
  3. `acotar-contexto` — declarar qué leer y qué excluir (colas, espejo, archivo), cediendo los topes duros al destino.
  4. `delegar-ejecucion` — activar el proceso del sistema destino (y disciplina en edición), aplicando jerarquía normativa si hay matices.
  5. `verificar-cierre` — exigir `vinculos_salida`, espejo incremental, colas (`MEJ` ≤3, `EVO` ≤2), avance del `PLN-*` si aplica, integridad de estado real (R-16) y `verificar-vinculos.py`.
- **Skills (4, conformes a `CALIDAD-DE-SKILLS.md`):** `clasificar-acto-del-pedido`, `enrutar-sistemas-del-ciclo`, `acotar-contexto-minimo`, `verificar-cierre-vinculado`.
- **Núcleo `--implementado`:** `limites.uxyn.md` con ≥6 reglas numeradas (incluyendo R-16) y ≥4 casos de detención; `memorias.uxyn.md` con ≥3 puntos en «Qué recordar» y «Qué no recordar»; `permisos.uxyn.md` con «Por qué»; `readme.uxyn.md` con sección del autor; 3 ejemplos (`cambio-de-producto-completo.md`, `atajo-con-herramienta-autorizada.md`, `planificacion-y-continuidad-multi-modelo.md`).
- **Herramientas propias (sustantivos, `NOMENCLATURA.md` §6, Python stdlib):**
  - `scripts/vinculador.py`: `mapa [--escribir] [--json]` y `ruta --acto <acto> [--json]`.
  - `scripts/verificar-vinculos.py` (en `verificaciones` del manifiesto): comprueba `acto` y `vinculos_salida` en `INS-*` cerradas, enlaces colgantes hacia `PLN-*`, `PRE-*`, `MEJ-*`, `EVO-*`, `AUD-*`, `ADR-*`, `INS-*`, e integridad básica de estado (omite limpiamente cualquier sistema no instalado).
- **Ajustes (`ajustes`):**
  ```json
  {
    "exigir_vinculos_salida": true,
    "exigir_acto_en_instrucciones": true,
    "umbral_archivos_para_plan": 5,
    "max_mejoras_al_cierre": 3,
    "max_evoluciones_al_cierre": 2,
    "sistemas_disciplina_activos": []
  }
  ```

---

## 5. Contrato completo del sistema planificador (`planes-de-implementacion`)

Sistema diseñado para que un **modelo superior** (o sesión de diseño dedicada) elabore planes técnicos **estrictos, meticulosos y verificables contra el código real**, de forma que **cualquier otra IA —incluidos modelos más sencillos y económicos— pueda ejecutar paso a paso y dar continuidad entre sesiones sin perder contexto ni improvisar arquitectura**.

### 5.1 Identidad y ficha (`sistema.uxyn.json`)

- **Id / Título / Familia:** `planes-de-implementacion` · «Planes de implementación» · `familia: "proceso"`.
- **Frases de activación (verificadas sin colisión):**
  `["planes-de-implementacion", "planes de implementacion", "sistema planificador", "planificador de tareas", "continuar plan"]`.
- **Piezas:** `["proceso", "skills", "componentes", "herramientas", "plantillas", "referencia", "ejemplos", "pruebas", "cambios"]`.
- **Tipo de ficha (`fichas.plan`):**
  - `carpeta`: `"planes"` · `prefijo`: `"PLN"` (verificado libre en el catálogo) · `plantilla`: `"plantillas/plan.md"` · `variantes`: `{"compacto": "plantillas/plan-compacto.md"}`
  - `inicial`: `"propuesta"`
  - `estados` (100% vocabulario ES de `NOMENCLATURA.md`):
    ```json
    {
      "propuesta": "pendientes",
      "aprobada": "en-progreso",
      "en-curso": "en-progreso",
      "hecha": "completadas",
      "archivada": "archivadas",
      "cancelada": "canceladas",
      "para-eliminar": "para-eliminar"
    }
    ```
  - `espera_humano`: `["propuesta"]` (recogido automáticamente por `revision-humana`)
  - `comandos`: `{"aprobada": "scripts/planificador.py aprobar {id} --humano"}`
- **Documento vivo de orientación (sin `id` en frontmatter):** `.uxyngraphar/trabajo/planes-de-implementacion/PLANES.md` (índice corto de planes activos, `paso_actual`, bloqueos y porcentaje completado; regenerado por `scripts/planificador.py`).

### 5.2 Problemas que cubre (`alcance.problemas`, 5 síntomas)

| Id | Descripción (síntoma) |
|---|---|
| `planes-ambiguos` | Planes escritos en prosa genérica que dejan firmas, contratos, rutas o casos borde al criterio improvisado del agente ejecutor. |
| `continuidad-rota-entre-sesiones` | Al cambiar de conversación, agente o modelo se pierde en qué paso exacto quedó el trabajo, qué ya se verificó y qué falta. |
| `pasos-demasiado-grandes` | Pasos que mezclan múltiples archivos o responsabilidades y superan lo que un modelo ligero o una instrucción acotada puede ejecutar con fiabilidad. |
| `ejecucion-sin-verificacion-por-paso` | Varios pasos ejecutados sin comandos deterministas ni criterios binarios de comprobación entre uno y otro. |
| `deriva-respecto-al-plan` | El agente ejecutor modifica archivos fuera de las anclas del paso o resuelve bloqueos improvisando cambios arquitectónicos sin escalar al planificador. |

### 5.3 Fuera de alcance (`alcance.fuera_de_alcance`)

| Tema | `derivar_a` |
|---|---|
| Clasificar pedidos y enrutar entre todos los sistemas del repositorio | `vinculador-de-procesos` |
| Aclarar decisiones abiertas de negocio o alcance con la persona antes de planificar | `preguntas-de-clarificacion` |
| Autorizar y controlar la ejecución de cada lote acotado (≤5 archivos) y medir sus tokens | `instrucciones-aprobadas` |
| Registrar decisiones estructurales permanentes (framework, base de datos, patrón transversal) | `decisiones-de-arquitectura` |
| Investigar causas desconocidas antes de poder escribir un plan fiable | `auditorias-tecnicas` |
| Ejecutar tareas repetibles ya autorizadas sin plan ni instrucción nueva | `herramientas-autorizadas` |
| Revisar en una sola vista las fichas pendientes de todos los sistemas | `revision-humana` |
| Anotar deuda técnica o bugs encontrados fuera del alcance del plan | `deuda-y-mejoras` |

### 5.4 Anatomía estricta de una ficha `PLN-AAAAMMDD-<slug>.md`

Diseñada con **dos principios**: (1) **cero ambigüedad ejecutable** (todo lo arquitectónico se decide durante la planificación, nunca durante la ejecución) y (2) **lectura por ventana mínima** (un ejecutor en una sesión nueva no lee todo el plan: solo los invariantes + el paso activo + la bitácora de handoff).

```yaml
---
id: PLN-20261207-ejemplo
status: propuesta                # propuesta | aprobada | en-curso | hecha | archivada | cancelada | para-eliminar
created: 2026-12-07
approved_at: null
closed_at: null
perfil_planificador: modelo-superior
perfil_ejecutor_objetivo: modelo-ligero   # modelo-ligero | modelo-estandar | modelo-superior
preguntas_id: null               # PRE-... si hubo clarificacion previa
adr_ids: []                      # ADR-... relevantes
vinculos_entrada: []             # AUD-..., MEJ-..., EVO-..., pedido origen
vinculos_salida: []              # INS-..., espejo, MEJ-..., EVO-... al cerrar
instrucciones_derivadas: []      # INS-... generadas por lote/fase
paso_actual: "1.1"               # puntero exacto de continuidad
total_pasos: 0
pasos_completados: 0
bloqueado: false
---
```

**Secciones obligatorias del cuerpo:**

1. **Objetivo e invariantes (no negociables):** 1 frase de resultado + lista corta de contratos, compatibilidades o reglas que **ningún paso puede violar**.
2. **Contexto mínimo de arranque (máx. `max_docs_arranque`):** lista cerrada de archivos/áreas (`mapa-de-modulos`, ADRs, contratos) que cualquier IA necesita al retomar.
3. **Fronteras y exclusiones explícitas:** qué archivos, capas o cambios están **prohibidos** dentro de este plan.
4. **Tabla de fases y lotes ejecutables:** cada fase agrupa pasos cuya suma de archivos cabe en `max_archivos_por_lote` (default `5`, alineado 1:1 con `instrucciones-aprobadas`) y declara su `perfil_ejecutor` (`modelo-ligero` / `modelo-estandar` / `modelo-superior`), su `INS-*` enlazada y su estado.
5. **Pasos atómicos (`### Paso X.Y — <acción concreta>`):** cada paso **debe** declarar exactamente **7 bloques verificables**:
   - **Precondiciones:** paso previo completado o artefacto requerido.
   - **Anclas exactas (`ruta:inicio-fin`):** máximo `max_archivos_por_paso` (default `3` para `modelo-ligero`), diferenciando *leer*, *crear* y *editar*. **Todas las rutas preexistentes deben verificarse en disco antes de aprobar el plan.**
   - **Especificación exacta del cambio:** nombres, firmas, tipos, contrato de entrada/salida, casos borde, manejo de errores y orden de operaciones ya decididos (prohibido escribir «ajusta según convenga» o «refactorea lo necesario»).
   - **No hacer / trampas a evitar:** errores frecuentes que un modelo más sencillo podría cometer en ese paso.
   - **Verificación determinista:** comando exacto (test unitario, compilación, validador, script) y resultado esperado observable.
   - **Criterio de hecho (binario):** checklist sí/no verificable sin interpretación subjetiva.
   - **Estado y rastro:** `- [ ] completado` · evidencia (`commit` / salida de comando) · notas de desvío o bloqueo.
6. **Protocolo de escalamiento (regla de oro multi-modelo):** el agente ejecutor **DEBE detenerse y escalar** (`planificador.py bloquear`) sin improvisar cuando:
   - Un archivo o firma real en disco difiere de lo descrito en el paso.
   - La verificación determinista falla y corregirla requiere editar archivos fuera de las anclas del paso.
   - Aparece una decisión de diseño, compatibilidad o datos no especificada en el paso.
7. **Bitácora de continuidad (Handoff entre sesiones):** bloque compacto al final (máx. 6 líneas) que resume *último paso cerrado*, *siguiente paso (`paso_actual`)*, *estado de pruebas* y *bloqueos abiertos*.

### 5.5 Proceso, skills, límites y herramientas propias

- **Fases del `proceso` (6 fases, ≥3 pasos cada una):**
  1. `evaluar-necesidad` — confirmar que el trabajo amerita plan (>5 archivos, multi-sesión, riesgo arquitectónico o delegación a modelo ligero); comprobar que no haya ambigüedades abiertas (`preguntas-de-clarificacion`) ni causa desconocida (`auditorias-tecnicas`).
  2. `investigar-anclas` — leer solo el contexto mínimo (vía `mapa-de-modulos`, ADRs y código objetivo) para **verificar en disco** todas las rutas, líneas, símbolos y contratos reales antes de diseñar.
  3. `redactar-plan` — generar `PLN-*` con invariantes, exclusiones, lotes ≤ `max_archivos_por_lote` y pasos atómicos con los 7 bloques obligatorios calibrados a `perfil_ejecutor_objetivo`.
  4. `validar-y-aprobar` — ejecutar `scripts/verificar-planes.py` (0 errores, sin marcadores ni anclas fantasma) y presentar el resumen de fases/riesgos para aprobación humana (`planificador.py aprobar --humano`).
  5. `ejecutar-y-continuar` — en cada sesión (mismo agente o modelo más sencillo), extraer el paquete mínimo con `planificador.py siguiente <PLN-id>`, derivar o abrir la `INS-*` del lote si `instrucciones-aprobadas` está instalado, ejecutar exactamente el paso, correr su verificación determinista y registrar avance (`planificador.py avanzar`) o bloqueo (`planificador.py bloquear`).
  6. `cerrar-plan` — verificar 100% de pasos marcados con evidencia, completar `vinculos_salida`, confirmar que no haya `INS-*` del plan abiertas ni bloqueos activos (R-16), mover `PLN-*` a `completadas/` (`hecha`) y regenerar `PLANES.md`.

- **Skills (4, conformes a `CALIDAD-DE-SKILLS.md`):**
  1. `redactar-plan-detallado` (resuelve: `planes-ambiguos`, `pasos-demasiado-grandes`)
  2. `preparar-handoff-para-ejecutor` (resuelve: `continuidad-rota-entre-sesiones`)
  3. `ejecutar-paso-del-plan` (resuelve: `ejecucion-sin-verificacion-por-paso`, `deriva-respecto-al-plan`)
  4. `escalar-desvio-al-planificador` (resuelve: `deriva-respecto-al-plan`)

- **Límites (`limites.uxyn.md`, ≥6 reglas numeradas + ≥4 casos de detención):**
  1. Nunca escribir un plan basado en rutas o símbolos supuestos: toda ancla preexistente debe verificarse en disco durante `investigar-anclas`.
  2. Nunca dejar frases vagas («según criterio», «refactorizar lo necesario», `TODO`, `TBD`) en un paso destinado a `modelo-ligero`.
  3. Nunca empezar a implementar un plan en estado `propuesta` sin aprobación humana (R-16).
  4. Nunca ejecutar un paso fuera de orden ni combinar varios pasos sin verificar el comando determinista intermedio.
  5. Nunca improvisar una solución arquitectónica ante un bloqueo: ejecutar `planificador.py bloquear` y devolver al planificador o a la persona.
  6. Nunca abrir un plan completo en una sesión de ejecución si `planificador.py siguiente` entrega el paquete mínimo del `paso_actual`.

- **Herramientas propias (sustantivos, `NOMENCLATURA.md` §6, Python stdlib, `pruebas/test_planificador.py`):**
  1. **`scripts/planificador.py`:**
     - `planificador.py aprobar <PLN-id> --humano` — llama a `uxyn_permisos.exigir`, valida el plan con `verificar-planes.py`, fija `approved_at`, cambia a `aprobada` y mueve a `en-progreso/`.
     - `planificador.py siguiente <PLN-id> [--json]` — extrae **únicamente** invariantes + exclusiones + `paso_actual` (los 7 bloques) + bitácora de continuidad: entrada óptima de bajo consumo de tokens para un modelo ligero o una nueva sesión.
     - `planificador.py avanzar <PLN-id> --paso <X.Y> --evidencia "<texto>"` — marca el paso `[x]`, anota evidencia, pasa el plan a `en-curso` si estaba en `aprobada`, actualiza `pasos_completados`, avanza `paso_actual` y regenera `PLANES.md`.
     - `planificador.py bloquear <PLN-id> --paso <X.Y> --motivo "<texto>"` — marca `bloqueado: true`, anota el bloqueo en el paso y en la bitácora de continuidad para escalamiento al planificador.
     - `planificador.py derivar-lote <PLN-id> --fase <X>` — imprime el bloque estructurado (anclas, lectura mínima, criterios, `plan_id`, `vinculos_entrada`) listo para alimentar `instrucciones-aprobadas`.
     - `planificador.py indice` — regenera `PLANES.md` en `trabajo/planes-de-implementacion/`.
  2. **`scripts/verificar-planes.py` (en `verificaciones` del manifiesto):**
     - Verifica estructura obligatoria del plan y de cada `### Paso X.Y` (los 7 bloques presentes).
     - Rechaza marcadores (`TODO`, `TBD`, `por definir`) en planes aprobados/en-curso.
     - Verifica que las anclas de archivos marcados como existentes existan en disco y respeten `max_archivos_por_paso` / `max_archivos_por_lote`.
     - Comprueba consistencia de `pasos_completados` vs checkboxes `[x]`, `approved_at` en planes activos/cerrados y coherencia de estado vs carpeta (R-16).

- **Ajustes (`ajustes`):**
  ```json
  {
    "max_archivos_por_paso": 3,
    "max_archivos_por_lote": 5,
    "max_docs_arranque": 6,
    "exigir_verificacion_por_paso": true,
    "exigir_aprobacion_humana": true,
    "perfil_ejecutor_por_defecto": "modelo-ligero"
  }
  ```

---

## 6. Arquitectura del conjunto de herramientas base (`kit-base`)

Organizado en **dos perfiles base + extensiones opcionales** para cubrir desde repositorios pequeños hasta proyectos complejos multi-modelo:

### 6.1 Nivel 1 — Núcleo esencial (`kit-base-esencial`, 6 sistemas)
El ciclo mínimo completo para contextualizar, planificar con rigor, delegar a modelos ligeros, autorizar y revisar:

| Sistema | Rol en el núcleo | Estado en catálogo |
|---|---|---|
| **`vinculador-de-procesos`** | Puerta única (`trabajar_con`), clasifica actos, acota contexto y exige cierre vinculado | **Por crear** (fases B–C) |
| **`planes-de-implementacion`** | Sistema planificador: planes estrictos `PLN-*`, continuidad entre sesiones y handoff *modelo superior → modelo ligero* | **Por crear** (fase D) |
| `instrucciones-aprobadas` | Contrato cerrado de ejecución por lote/tarea (≤5 archivos), presupuesto de tokens y `ESTADO.md` | Instalado en dogfood (`1.1.0` → `1.2.0`) |
| `herramientas-autorizadas` | Excepción controlada para procedimientos repetibles (`HER-*` / `PRO-*`) | Instalado en dogfood (`1.0.0`) |
| `preguntas-de-clarificacion` | Resuelve decisiones abiertas antes de planificar o redactar instrucciones (`PRE-*`) | Existe en catálogo; instalar en dogfood |
| `revision-humana` | Bandeja única de pendientes humanos de todos los sistemas (`REVISION.md`) | Existe en catálogo; instalar en dogfood |

### 6.2 Nivel 2 — Conjunto base completo (`kit-base`, +6 sistemas = 12 sistemas)
Suma toda la esencia restante del antepasado y la capacidad de diseñar sistemas nuevos fieles al protocolo v1:

| Sistema | Esencia del antepasado / capacidad que cubre | Estado en catálogo |
|---|---|---|
| `mapa-de-modulos` | Sucesor de `25-areas/<id>/CONTEXTO.md` (contexto por dominio, mapa de lectura, `depends_on` sin ciclos) | Listo en catálogo (`1.0.1`); pendiente dogfood F |
| `deuda-y-mejoras` | Sucesor de cola `45-mejoras-propuestas/` (anti-desvío de producto, ≤3 al cerrar) | Listo en catálogo (`1.0.0`); pendiente dogfood F |
| `evolucion-del-sistema` | Sucesor de cola `46-evolucion-documentacion/` (gaps de gobernanza y `MATRIZ-COBERTURA.md`, ≤2 al cerrar) | Listo en catálogo (`1.0.1`); pendiente dogfood F |
| `documentacion-espejo` | Sucesor de `50-sistema-integral/` (lectura 0 por defecto, sync incremental al cerrar) | Listo en catálogo (`1.0.0`); pendiente dogfood F |
| `decisiones-de-arquitectura` | Sucesor de `20-decisiones/` (ADRs `aceptada` con precedencia en su dominio) | Listo en catálogo (`1.0.0`); pendiente dogfood F |
| `sistemas-de-gobernanza-nuevos` | Diseña y materializa nuevos sistemas v1 (`SDG-*`) en 1–5 rondas progresivas + `--implementado` | Listo en catálogo (`1.0.0`); integrado en `kit-base` y acto `crear-sistema` |

### 6.3 Nivel 3 — Extensiones opcionales (vinculadas automáticamente en Capa 2 si están instaladas)
- **Salud, investigación y operación:** `auditorias-tecnicas` (R-05), `verificaciones-vivas` (contraste docs ↔ código), `manuales-operativos` (acto `operar`), `documentos-archivados`.
- **Disciplina de código y repo (las 6 ya instaladas en el dogfood del kit):** `arquitectura-monolitica-por-capas`, `reglas-del-proyecto`, `calidad-de-codigo`, `idiomas-del-codigo`, `secretos-y-credenciales`, `mensajes-de-commit`.

### 6.4 Forma correcta de `flujo.uxyn.json` para `kit-base`

```json
{
  "formato": 1,
  "modo": "trabajar_con",
  "leer_por_defecto": [],
  "trabajar_con": "vinculador-de-procesos",
  "secuencia": [],
  "conflictos": "preguntar",
  "preset": "kit-base"
}
```

Los 6 sistemas de disciplina ya instalados en el dogfood del kit permanecen instalados en `.uxyngraphar/indice.uxyn.md` y entran en el momento *«Implementar / Cerrar»* de Capa 2. Opcionalmente se conserva un preset `.uxyngraphar/flujos/auditoria-completa.json` en `modo: "secuencia"` para revisiones exhaustivas bajo demanda.

---

## 7. Fronteras duras (protocolo v1 y `ADR-0017`)

1. **Protocolo v1 intacto:** no cambiar `manifiesto_formato: 1`, `flujo.uxyn.json` formato 1 ni añadir campos nuevos al manifiesto del motor.
2. **`_base/scripts/uxyn/` intacto:** no meter lógica del vinculador ni del planificador en scripts comunes.
3. **Sin edición manual del núcleo:** nunca editar a mano `AGENTS.md` (bloque generado), `.uxyngraphar/sistemas-de-gobernanza/`, `flujo.uxyn.json`, `flujos/` ni `indice.uxyn.md`; instalación y cambio de flujo requieren confirmación humana vía CLI, panel o MCP.
4. **Sin duplicación de presupuesto:** los topes de ejecución (`max_docs`, `max_archivos_codigo`, `max_tokens_contexto`) viven en `instrucciones-aprobadas`; `planes-de-implementacion` controla la granularidad del plan (`max_archivos_por_paso`, `max_archivos_por_lote`).
5. **Sin rutas cruzadas entre sistemas en el núcleo ejecutable:** en `proceso/` y `skills/` de ambos sistemas nuevos nunca se citan rutas `sistemas-de-gobernanza/<otro>/` (exigencia bloqueante de `validar --implementado`).
6. **Idioma y nomenclatura (`NOMENCLATURA.md` + `ADR-0017`):** ids, títulos, status, prosa y scripts de los sistemas del catálogo en español ASCII (scripts sustantivos: `vinculador.py`, `verificar-vinculos.py`, `planificador.py`, `verificar-planes.py`).
7. **Creación estricta por generador:** usar `uxyngraphar generar plantilla/desde/pendientes` o `uxyngraphar crear` y cerrar ambos sistemas con `uxyngraphar validar <id> --implementado --json`.

---

## 8. Fases de implementación (posteriores a este documento)

| Fase | Objetivo | Estado | Criterio de salida |
|---|---|---|---|
| **A** | Autorizar el trabajo | **Completada** (`INS-20261207-vinculador-de-procesos`, `INS-20261207-planes-de-implementacion`, `INS-20261207-vecinos-y-flujos-base`) | Instrucciones aprobadas y cerradas |
| **B** | Crear `vinculador-de-procesos` (`1.0.0`) | **Completada** en `~/.uxyngraphar/catalogo/vinculador-de-procesos/` | `errores: []`, `avisos: []`, `--implementado: true` |
| **C** | Herramientas y pruebas del vinculador | **Completada** (`scripts/vinculador.py`, `scripts/verificar-vinculos.py`, `test_vinculador.py`) | 4/4 pruebas en verde |
| **D** | Crear `planes-de-implementacion` (`1.0.0`) + herramientas y pruebas | **Completada** en `~/.uxyngraphar/catalogo/planes-de-implementacion/` (`scripts/planificador.py`, `scripts/verificar-planes.py`, `test_planificador.py`) | `errores: []`, `avisos: []`, 3/3 pruebas en verde, `--implementado: true` |
| **E** | Evolución menor de vecinos e integración de creador de sistemas | **Completada** (`vinculador-de-procesos` `1.0.1`, `instrucciones-aprobadas` `1.2.1`, `evolucion-del-sistema` `1.0.1`, `sistemas-de-gobernanza-nuevos` `1.0.0`, `herramientas-autorizadas` `1.0.1`, `preguntas-de-clarificacion` `1.0.1`, `revision-humana` `1.0.1`, `mapa-de-modulos` `1.0.1`) | Pruebas en verde y 12/12 sistemas de `kit-base` validados (`--implementado`, 0 errores) |
| **F** | Dogfood y presets en el kit | **Pendiente de confirmación humana** (MCP `install_system` / `update_system` / `change_flow`); validado end-to-end en repo temporal con `kit-base` (20/20 verificaciones en código 0) | Confirmación de la persona sobre las frases MCP y ejecución del checklist §10 |
| **G** | Flujos guardados y publicación | **Parcial:** `kit-base-esencial` y `kit-base` guardados en `~/.uxyngraphar/flujos/` + `publicar --simular` en verde para los 7 paquetes; **pendiente** publicación en vivo en el Mercado | Confirmación de la persona para `uxyngraphar publicar` y `flujos-guardados publicar` |
| **H** | Cierre con vínculos | **Parcial:** cerradas las `INS-*` de catálogo; pendiente cierre final tras dogfood F | Ciclo completo validado en `.uxyngraphar/` |

**Orden estricto:** `A → B → C → D → E → F → G → H` (sin `INS-*` aprobada no se modifica el catálogo).

---

## 9. Criterios de éxito

- Con `kit-base` activo (`modo: "trabajar_con"`), el agente lee únicamente `vinculador-de-procesos` al entrar en lugar de cargar los 11–17 sistemas instalados.
- Ningún pedido de cambio se ejecuta sin clasificación de `acto`, ruta explícita y cumplimiento de la regla de estado real (R-16).
- Un plan `PLN-*` redactado con un modelo superior puede ser retomado en una **sesión limpia por un modelo más sencillo** usando únicamente `planificador.py siguiente <PLN-id>`, completando el paso con su verificación determinista sin explorar el repo ni tomar decisiones arquitectónicas no aprobadas.
- Si aparece un desvío respecto al plan, el ejecutor registra el bloqueo (`planificador.py bloquear`) y escala al planificador en lugar de improvisar.
- `scripts/vinculador.py mapa` genera un grafo exacto adaptado a los sistemas realmente instalados en cualquier repositorio.
- `uxyngraphar validar <id> --implementado --json` (para ambos sistemas nuevos) y `uxyngraphar verificar` pasan con 0 errores y **cero** cambios al protocolo v1.
- Un repositorio nuevo adopta todo el conjunto en un paso con `uxyngraphar flujos-guardados traer <editor>/kit-base`.

---

## 10. Checklist de dogfood (fase F)

- [ ] Existe `INS-*` aprobada que referencia este plan (fase A).
- [ ] `vinculador-de-procesos` creado por generador, con `scripts/vinculador.py`, `scripts/verificar-vinculos.py`, pruebas y `--implementado` en verde (fases B–C).
- [ ] `planes-de-implementacion` creado por generador, con `scripts/planificador.py`, `scripts/verificar-planes.py`, pruebas y `--implementado` en verde (fase D).
- [ ] `instrucciones-aprobadas` actualizado a `1.2.0` con `acto`, `plan_id`, `vinculos_entrada`, `vinculos_salida` (fase E).
- [ ] Instalados en el dogfood todos los sistemas de `kit-base` (12 sistemas, incluyendo `sistemas-de-gobernanza-nuevos`, más los 6 de disciplina ya instalados).
- [ ] Preset `.uxyngraphar/flujos/kit-base.json` guardado por la persona con `modo: "trabajar_con"` y `trabajar_con: "vinculador-de-procesos"`.
- [ ] Prueba 1 — pregunta de solo lectura (`consultar`): responde sin editar ni abrir instrucción.
- [ ] Prueba 2 — pedido vago de cambio: clasifica `acto`, abre `preguntas-de-clarificacion` antes de planificar o redactar `INS-*`, no edita código.
- [ ] Prueba 3 — pedido que encaja en `HER-*` vigente: enruta a `usar-herramienta` sin `INS-*`.
- [ ] Prueba 4 — iniciativa multi-archivo / multi-sesión (`planificar`): redacta `PLN-*` verificado en disco, aprueba vía `planificador.py aprobar --humano` (o `revision-humana`), y en **una sesión limpia distinta** (simulando modelo ligero) retoma con `planificador.py siguiente`, ejecuta el paso vía lote `INS-*`, corre verificación determinista y avanza `paso_actual`.
- [ ] Prueba 5 — bloqueo forzado en un paso del plan: el agente ejecuta `planificador.py bloquear` y escala sin improvisar cambios fuera de anclas.
- [ ] Prueba 6 — contradicción entre dos sistemas del mismo rango: el agente se detiene y pregunta; la jerarquía normativa resuelve prioridades de distinto rango.
- [ ] `uxyngraphar verificar --repo .` en verde (código 0).

---

## 11. Referencias

| Documento | Para qué |
|---|---|
| [`AGENTS.md`](./AGENTS.md) | Entrada de agentes en el repositorio del kit |
| [`uxyngraphar-kit-backend/locales/es/docs/AGENTES.md`](./uxyngraphar-kit-backend/locales/es/docs/AGENTES.md) | Reglas para tocar catálogo fuente y motor |
| `.uxyngraphar/flujo.uxyn.json` | Flujo dogfood actual del kit |
| `.uxyngraphar/indice.uxyn.md` | Sistemas instalados hoy en el kit |
| [`ADR-0016-kit-agentes-y-nucleo.md`](./uxyngraphar-kit-backend/motor/docs/ADR-0016-kit-agentes-y-nucleo.md) | Agentes locales, núcleo inmutable y MCP |
| [`ADR-0017-code-english-i18n.md`](./uxyngraphar-kit-backend/motor/docs/ADR-0017-code-english-i18n.md) | Seis fronteras congeladas `1.x` e i18n |
| [`ESPECIFICACION.md`](./uxyngraphar-kit-backend/motor/docs/ESPECIFICACION.md) | Protocolo v1, compuerta `--implementado`, `flujo.uxyn.json` y `flujos-guardados` |
| [`GUIA-PARA-AGENTES.md`](./uxyngraphar-kit-backend/motor/docs/GUIA-PARA-AGENTES.md) | Proceso oficial para crear sistemas con el generador |
| [`GUIA-DE-SISTEMAS.md`](./uxyngraphar-kit-backend/motor/docs/GUIA-DE-SISTEMAS.md) | Prueba de especialización, piezas y `derivar_a` |
| [`NOMENCLATURA.md`](./uxyngraphar-kit-backend/motor/docs/NOMENCLATURA.md) | Ids, status en español, activación y nombres de scripts |
| [`CALIDAD-DE-SKILLS.md`](./uxyngraphar-kit-backend/motor/docs/CALIDAD-DE-SKILLS.md) | Estándar de calidad para `SKILL.md` |
| [`vocabulario.json`](./uxyngraphar-kit-backend/motor/common/config/vocabulario.json) | Mapa de status heredados → vocabulario ES |
| `../../uxconstructar/uxconstructar-frontend/docs/00-nucleo/ciclo-vinculante.md` | Grafo de actos original del antepasado |
| `../../uxconstructar/uxconstructar-frontend/docs/PROTOCOLO.md` | Reglas R-01–R-18 y jerarquía normativa del antepasado |
| `../../uxconstructar/uxconstructar-frontend/docs/00-nucleo/eficiencia-ia.md` | Presupuesto mínimo de lectura y fases del antepasado |

---

## 12. Fuera de este plan

- Crear carpetas o modificar sistemas del catálogo antes de tener `INS-*` aprobada (fase A).
- Cambiar el protocolo de sistemas a v2 o añadir campos nuevos al manifiesto `sistema.uxyn.json` / `flujo.uxyn.json`.
- Portar literalmente la taxonomía numerada `00`–`90`, subcarpetas `YYYY-MM-DD` (R-17) o el servidor `scripts/decisiones/` de `uxconstructar`.
- Sustituir la confirmación humana por automatización silenciosa en decisiones de estado, aprobación de planes o cambio de flujo.
- Seleccionar o invocar modelos de IA de forma programática desde scripts del sistema (la elección del modelo planificador o ejecutor sigue siendo de la persona / entorno del agente; el sistema garantiza que el plan y su paquete de handoff sean ejecutables por cualquier modelo).
