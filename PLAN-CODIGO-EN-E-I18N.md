# Plan: código en inglés + i18n del kit

**Estado:** plan técnico cerrado y auditado contra el monorepo (listo para aprobar ADR-0017 e instrucción `INS-*` antes de ejecutar).  
**Versión base auditada:** motor `1.8.3` (último ADR: `ADR-0016`).  
**Alcance principal:** [`uxyngraphar-kit`](.).  
**Alcance colateral coordinado (PRs mínimos de compatibilidad):** [`uxyngraphar-backend`](https://github.com/uxlelmar-eaac/uxyngraphar-backend-), [`uxyngraphar-landing`](https://github.com/uxlelmar-eaac/uxyngraphar-landing) y docs de [`uxyngraphar-frontend`](https://github.com/uxlelmar-eaac/uxyngraphar-frontend) **solo** en los puntos de acoplamiento directo demostrados en §3.  
**Origen del error:** al inicio se mezcló (1) ruta de locale no ASCII (`español/` → ya corregido a `spanish/` en `1.8.2`) y (2) **código e identificadores en español** para facilitar pantallas; la intención correcta es **código siempre en inglés ASCII** y **pantallas/contenido por locale**.

---

## 1. Decisiones fijadas

1. **Todo lo que sea código del motor → inglés ASCII.** Incluye módulos Python, funciones, clases, variables, nombres de archivo y carpetas del motor, clases CSS (renombre gradual), slugs técnicos/hash del panel, **comandos y flags CLI**, **rutas `/api/*`**, **códigos de error y acciones de API**, **nombres/argumentos de tools y prompts MCP**, y **variables de entorno `UXYNGRAPHAR_*`** (con alias ES).
2. **Arquitectura de idiomas (escalable y mantenible):** un **solo motor** compartido + **packs de locale** ISO 639-1 (`es`, `en`, …). **No** duplicar árboles `spanish/` + `english/` con Python/JS copiado.
3. **Pantallas y contenido** (copy de UI, `--help` de CLI, docs de producto, errores de `casa.py` / `argparse`, mensajes al usuario) viven en locale packs; el código solo referencia **claves**.
4. **Contratos públicos** pasan a inglés canónico con **alias en español** durante toda la serie **`1.x`** (mínimo una minor completa y nunca retirados antes de coordinar backend, CI de usuarios y protocolo de sistemas).
5. **Versionado (restricción crítica de ecosistema):** toda esta migración se ejecuta en **`1.x`** (`1.9.x`, `1.10.x`, …). **NO se hace bump a `2.0.0`** como parte de este plan porque los 28+ sistemas publicados y de `MI SISTEMAS` declaran `"motor": ">=1.0,<2"` y `especificacion.py` rechaza cualquier sistema si `VERSION_MOTOR >= 2.0.0` (ver §2 #2 y §7 E-01).
6. **Decisiones de naming cerradas** (sin ambigüedades pendientes):
   - `modules/equipo` → **`modules/device`** (gestiona la máquina local: `casa`, `herramienta`, `conexiones`, `ia_local`, `remoto`, no un "team").
   - `casa.py` → **`kit_home.py`** (evita colisión semántica con la vista `home` del panel).
   - `retirar` (CLI) → **`detach`** (quita uxyngraphar de un proyecto; distinto de `uninstall` global).
   - `herramienta` → **`tool`**, `andamiar` → **`scaffold`**, `pieza` → **`piece`**, `accesos` → **`shortcuts`**, `respaldo` → **`backup`**.

```mermaid
flowchart LR
  subgraph code [Motor compartido EN]
    CLI[CLI English verbs + ES aliases]
    API[Panel API English paths + ES aliases]
    MCP[MCP English tools + ES call aliases]
    WebJS[Panel JS EN + i18n]
  end
  subgraph locales [Locale packs]
    es[locales/es]
    en[locales/en]
    more[locales/xx]
  end
  subgraph frozen [Contratos congelados v1.x]
    Proto[Protocolo sistemas v1 / uxyn_base]
    Home[~/.uxyngraphar layout en disco]
    Wire[Wire HTTP remoto.py <-> backend]
  end
  code -->|"t(key)"| locales
  code -.->|sin romper| frozen
  locales -->|strings docs help UI| User[Usuario]
```

---

## 2. Fronteras duras: qué NO se renombra en este plan (contratos congelados v1.x)

Mezclar código interno con contratos persistidos o inter-repositorio rompe instalaciones reales. Estas **6 capas quedan congeladas** en la serie `1.x`:

| # | Capa congelada | Qué incluye exactamente | Por qué NO se toca en este plan | Cuándo cambiaría |
|---|----------------|-------------------------|----------------------------------|------------------|
| 1 | **Protocolo de sistemas v1 en disco** | Nombres sellados (`sistema.uxyn.json`, `integridad.uxyn.json`, `readme.uxyn.md`, `sistema.uxyn.md`, `memorias.uxyn.md`, `limites.uxyn.md`, `permisos.uxyn.md`, `ajustes.uxyn.json`, `indice.uxyn.md`, `flujo.uxyn.json`), carpetas de proyecto (`.uxyngraphar/sistemas-de-gobernanza/<id>/`, `.uxyngraphar/trabajo/<id>/`, `memorias/MEM-*`, `propuestas-de-mejora/PMS-*`, `scripts/uxyn/`), y claves de `sistema.uxyn.json` (`manifiesto_formato: 1`, `titulo`, `activacion`, `entrada`, `verificaciones`, `fichas`, `permisos`, `alcance`, `piezas`, `proceso`, `andamiaje`, `extensiones`). | Los 28+ sistemas de `MI SISTEMAS`, proyectos adoptados y `uxyngraphar-backend/src/modules/governance-systems/domain/system-artifact.ts` validan `FORMATO_MANIFIESTO = 1` y hashes SHA-256 en `integridad.uxyn.json`. | ADR independiente de **Protocolo v2**. |
| 2 | **Compatibilidad SemVer `motor` (`>=1.0,<2`)** | `motor/VERSION` permanece en `1.x.y` durante todo este plan. | `especificacion.py` exige techo `<2` y **todos** los sistemas existentes declaran `"motor": ">=1.0,<2"`. Subir a `2.0.0` invalida el 100 % del catálogo publicado. | Solo junto con ADR de Protocolo v2 y migración de catálogo. |
| 3 | **Layout en disco de la casa (`~/.uxyngraphar/`)** | `actual`, `versiones/`, `.completa`, `instalacion.json`, `casa.json`, `proyectos.json`, `ultima-instalacion.json`, `panel.json`, `conexiones.json`, `flujos/`, `catalogo/`, `papelera/`, `respaldos/`, `huellas/`, `recibos/`, `alertas/`, `registros/`, `sistemas-de-gobernanza/` (caché), y `ARCHIVOS.sha256` dentro del zip de release. | Los lanzadores ya instalados (`~/.local/bin/uxyngraphar`, `uxyngraphar-lanzador.py`), `CASA_DATOS` en respaldos y los rollbacks (`uxyngraphar usar 1.8.x`) leen estas rutas exactas. Solo se añaden claves opcionales a `casa.json` (p. ej. `"lang"`). | Nunca en `1.x`. |
| 4 | **Contrato HTTP de red `remoto.py` / `agente.py` ↔ `uxyngraphar-backend`** | Rutas `/v1/dispositivo/{codigo,token,sesion}`, `/v1/sistemas/...`, `/v1/me/biblioteca` y sus payloads JSON (`codigo_dispositivo`, `equipo`, `estado: pendiente\|lento\|denegado\|caducado\|aprobado`), además de los códigos `AgenteError` de contrato uxyn 2 (`SIN_IA`, `LIMITE`, `PROVEEDOR`, `SOLICITUD`, `INTERNO`) y la detección `_SIN_IA`. | `devices-public.controller.ts` y `governance-systems-public.controller.ts` del backend en producción sirven esos endpoints y claves exactas. Renombrar el código Python de `remoto.py`/`agente.py` a EN **no** debe alterar las rutas ni claves JSON de red. | Plan coordinado `backend` + `kit` con endpoints duales. |
| 5 | **Asset público del instalador y marca de integración CI/git** | Asset de GitHub Releases `instalar-uxyngraphar.py` (opcionalmente publicar también `install-uxyngraphar.py` como copia idéntica), marca `MARCA = "uxyngraphar-integracion"`, ruta `.github/workflows/uxyngraphar-verificar.yml`, y salida de `uxyngraphar version` (`uxyngraphar X.Y.Z`) y `_autocomprobar` (`ok X.Y.Z`). | Cada repo con integración activa (por defecto desde `1.7.0`) descarga `releases/latest/download/instalar-uxyngraphar.py` y ejecuta `verificar --repo . --formato json --trabajos 4`. Cambiar la marca impide a `desinstalar`/`integracion quitar` limpiar hooks y workflows existentes. | `instalar-uxyngraphar.py` y marca se mantienen en toda `1.x`. |
| 6 | **Salidas `--json` de CLI consumidas por automatización y backend** | Esquemas JSON actuales de `creador validar\|nuevo\|desde-spec\|empaquetar --json`, `generar plantilla`, `importar --json`, `extension declarar --json`, `verificar --formato json`, y prefijo `pendiente:` en stdout de `pieza` (mientras backend no pase a `--json`). | `uxyngraphar-backend/src/modules/creator/infrastructure/kit-cli.protocol.ts` y workflows CI de usuarios parsean estas claves exactas. | Migración versionada o `--json` nuevo en `pieza` + PR coordinado en backend. |

### Qué es “contenido de producto/catálogo” (no mezclar con código)

| Capa | Tratamiento |
|------|-------------|
| Ids de sistemas del catálogo (`calidad-de-codigo`, `idiomas-del-codigo`, …) y prosa de fichas | **Contenido de catálogo** (NOMENCLATURA). No se renombran con el motor. |
| `_base/scripts/uxyn/` (Fase 5) | **Código con contrato de protocolo v1:** solo refactor interno a EN manteniendo **shims permanentes con los nombres de archivo y funciones v1** (`uxyn_base.py`, `uxyn_fichas.py`, `verificar.py`, `verificar-integridad.py`, `memorias.py`, `fichas.py`, `mejoras.py`, `andamiar.py`) mientras `FORMATO_MANIFIESTO == 1`. |
| Mensajes al usuario (panel, `--help`, errores, `casa.mensaje_de_error`) | **Locale packs**, nunca literales en la lógica. |
| Commits / ramas | Ya en inglés (Conventional Commits). |

---

## 3. Mapa de impacto colateral en el monorepo (auditado)

Aunque el refactor de backend/frontend/landing no es el objetivo de este plan, **se verificaron acoplamientos duros** que romperían builds o producción si el kit se mueve sin PRs mínimos de coordinación:

| Repo hermano | Archivo exacto | Acoplamiento verificado | Qué se rompe si no se coordina | Acción obligatoria y momento |
|--------------|----------------|-------------------------|--------------------------------|------------------------------|
| `uxyngraphar-backend` | `Dockerfile:73-74`, `Containerfile:81-82`, `.env.production:67`, `.env.example:177` | `test -f "/opt/uxyngraphar-kit/español/motor/uxyngraphar.py"` y `UXYNGRAPHAR_KIT_DIR=/opt/uxyngraphar-kit/español/motor` *(ya roto para tags ≥ 1.8.2!)*. | **Fallo inmediato de build Docker** al actualizar `UXYNGRAPHAR_KIT_VERSION`. | **PR previo a Fase 4:** autodetectar `motor/uxyngraphar.py` → `spanish/motor/uxyngraphar.py` → `español/motor/uxyngraphar.py` en Dockerfile/Containerfile y `kitMotorDir()`. |
| `uxyngraphar-backend` | `src/modules/creator/infrastructure/kit-cli.protocol.ts` y `kit-protocol.port.ts` | Ejecuta `python3 -I uxyngraphar.py` con comandos ES (`creador validar\|nuevo\|desde-spec\|empaquetar`, `generar plantilla`, `importar`, `indice-sistema`, `extension declarar`, `pieza agregar\|quitar`), envs `UXYNGRAPHAR_SIN_RED`, `UXYNGRAPHAR_CATALOGO`, parsea JSON en español (`archivos`, `errores`, `avisos`, `valido`, `listo`, `preservacion`, `implementado`, `ruta`, `modo`) y parsea texto plano `l.startsWith('pendiente:')` (L286). | Creador web (validar, importar, generar, empaquetar, piezas, extensiones) falla en producción o devuelve `pending: []` en silencio si cambia `pendiente:` o las claves `--json`. | **Invariante en kit:** mantener alias CLI, envs ES, claves `--json` congeladas en `1.x`, y prefijo `pendiente:` (o añadir `--json` a `pieza` y migrar `kit-cli.protocol.ts` antes de tocar stdout de `pieza`). |
| `uxyngraphar-backend` | `devices-public.controller.ts`, `governance-systems-public.controller.ts`, `system-artifact.ts` | Claves HTTP en español para `remoto.py` y validación de `sistema.uxyn.json` / `integridad.uxyn.json` v1. | Login de dispositivo, descarga, publicación y Mercado dejan de funcionar. | Mantener congelados el wire HTTP de `remoto.py` y el protocolo v1 (§2 #1 y #4). |
| `uxyngraphar-landing` | `scripts/sync-catalog.mjs:19`, `src/modules/landing/model/catalog.test.ts:10`, `navigation.content.ts:49`, `site.config.ts:91`, `LandingPage.test.tsx:207` | Lee `../uxyngraphar-kit/español/motor/VERSION`, enlaza `blob/main/español/motor/ESPECIFICACION.md` y `releases/latest/download/instalar-uxyngraphar.py`. | `pnpm sync:catalog` y tests de landing fallan; enlace a especificación devuelve 404. | **PR paralelo a Fase 4:** actualizar rutas a `motor/VERSION` y `locales/es/docs/...` (o `motor/docs/SPECIFICATION.md`); mantener `instalar-uxyngraphar.py` en releases. |
| `uxyngraphar-frontend` | `content/documentacion/**/*.md`, `src/modules/ai/connections.ts:7` | Docs de usuario documentan `instalar-uxyngraphar.py`, `autoactualizar`, `reparar`, `flujo`, `indice`, `SYNC.md`. | Documentación desfasada respecto a los comandos canónicos EN. | **PR tras Fase 3/4:** actualizar `content/documentacion/` mostrando comandos canónicos EN (indicando equivalencia de alias ES). |
| Repos de usuarios con integración | `.github/workflows/uxyngraphar-verificar.yml`, `.git/hooks/pre-commit`, `.claude/settings.json`, `AGENTS.md`/`CLAUDE.md` | Workflows descargan `releases/latest/download/instalar-uxyngraphar.py` con `UXYNGRAPHAR_CONSOLA/SIN_ACCESOS/SIN_PATH=1` y ejecutan `verificar --repo . --formato json --trabajos 4`; `.claude/settings.json` bloquea `UXYNGRAPHAR_HUMANO`. | CI de terceros se rompe en el siguiente push; riesgo de bypass de seguridad si se habilita `UXYNGRAPHAR_HUMAN` antes de actualizar reglas `deny`. | Mantener compatibilidad total de release/CLI/envs (§2 #5) y aplicar secuencia de seguridad de §5.9 antes de habilitar `UXYNGRAPHAR_HUMAN`. |

---

## 4. Estado actual (inventario completo)

| Área | Escala real | Problema / Acoplamiento |
|------|------------:|-------------------------|
| Python en kit | ~298 `.py` (`48` `test_*.py`) | Identificadores y contratos en español; imports planos (`path_motor._Puente`), módulos partidos con `globals().update` y comparaciones por nombre de clase (`type(e).__name__ == "AgenteError"`). |
| Panel JS | 73 `.js` (~65 en `vistas/`) + `index.html` | Copy inline (`texto:`, placeholders, `aria-label`, `<html lang="es">`), ~10 claves `localStorage`/`sessionStorage`, cookie `uxyn_sesion`, hash `#/inicio`, `#c=...&bienvenida=1`. |
| Rutas panel | ~144 `/api/...` + 6 rutas propias en `panel.py` | Segmentos ES, `AUDITADAS` indexado por ruta ES, `MAX_CUERPO_IMPORTAR` chequeado en `do_POST()` antes de `_api()`, shutdown post-desinstalación en línea 172 de `panel.py`. |
| Códigos de error API | 12 en `rutas_panel_ayudas.py` + **15 en `panel.py`** | 27 códigos/acciones en español (`codigo_caducado`, `sin_sesion`, `abrir_de_nuevo`, `error_interno`, `ver_registro`, `ERRORES_HTTP`, `uxyn_*`). |
| CLI | ~50+ subcomandos + sub-acciones + `choices=` + `--json` | Verbos, flags y `choices=` en español (`cli_analizador.py`, `uxyngraphar.py`), `completado.py` introspecta `sub.choices`. |
| Variables de entorno | **26 `UXYNGRAPHAR_*`** | Casi todas en español; `UXYNGRAPHAR_HUMANO` está acoplada a reglas `deny` de `.claude/settings.json`. |
| MCP | 21 tools + 2 prompts + confirmación humana | `herramientas_mcp_nucleo.py` y `herramientas_mcp_escritura.py` con `confirmado_por_persona`, `frase_confirmacion` (`INSTALAR …`) y `annotations.capa`. |
| Instalador standalone | `arranque*.py` + `accesos.py` → `instalar-uxyngraphar.py` | Archivo único sin dependencias externas, **sintaxis Python 3.6**, **ASCII estricto (`a_ascii`)**, sin acceso a `locales/*.json` antes de bajar el zip. |
| Gobernanza propia del kit | 9 sistemas en `.uxyngraphar/` | `calidad-de-codigo` (`limite_lineas: 350`), `idiomas-del-codigo` (`ascii_estricto: true`, `raices: ["spanish/motor"]`), `documentacion-espejo`, `instrucciones-aprobadas` (`INS-20261202-adopcion-kit-en`), `arquitectura-monolitica-por-capas`. |
| CI del kit | `pruebas.yml`, `publicar.yml`, `pyproject.toml`, `cobertura.py` | Matriz Ubuntu + **Windows** (Python 3.10–3.14) con `-W error::ResourceWarning`; **suelo de cobertura 69 %**; lista explícita de 18 archivos `.py` en `mypy`; `working-directory: spanish`. |

**Doc obsoleta a corregir:** [`spanish/motor/docs/NOMENCLATURA.md`](uxyngraphar-kit-backend/motor/docs/NOMENCLATURA.md) aún habla de `ñ` / `espa%C3%B1ol`, y `pyproject.toml` L38 aún apunta `mypy_path` a `_base/scripts/comun` en vez de `_base/scripts/uxyn`.

---

## 5. Arquitectura objetivo (detallada y cerrada)

### 5.1 Layout del repo kit (objetivo Fase 4)

```text
uxyngraphar-kit/
  PLAN-CODIGO-EN-E-I18N.md
  motor/                         # código único EN (hoy spanish/motor/)
    i18n/                        # motor de traducciones Python (carga locales/*.json)
    modules/                     # cli, panel, catalog, repo, device, distribution
    facades/                     # fachadas planas (hoy fachadas/)
    distribution/                # bootstrap/publish (hoy distribucion/) + shims v1.x
    web/                         # index.html, css/, js/ (incl. js/i18n/), fonts/
    skills/                      # skills del kit actualizados a EN
    tests/                       # pruebas (hoy pruebas/)
    docs/                        # ADRs técnicos, ESPECIFICACION/SPECIFICATION, ARQUITECTURA
    VERSION
    CHANGELOG.md
    uxyngraphar.py               # punto de entrada conservado (lanzadores v1.x)
  governance-systems/
    _base/                       # protocolo (hoy spanish/sistemas-de-gobernanza/_base/)
  locales/
    es/
      cli.json
      panel.json
      errors.json                # incluye códigos API + ERRNO + JSONDecodeError
      argparse.json
      installer.json             # fuente compilada en instalar-uxyngraphar.py por publicar.py
      docs/                      # README y guías de producto en español
    en/
      cli.json
      panel.json
      errors.json
      argparse.json
      installer.json
      docs/
  scripts/                       # o raíz: panel, stop (parar), test (probar)
  README.md                      # índice bilingüe → apunta a locales/{en,es}/docs/
```

### 5.2 Resolución de idioma (precedencia determinista)

1. Flag explícito `--lang <es|en>` en CLI (si se pasa en ese comando).
2. Variable de entorno `UXYNGRAPHAR_LANG` (p. ej. `en`, `es`, `en-US` → normalizar prefijo ISO 639-1 a minúsculas `en`).
3. Preferencia persistida en `~/.uxyngraphar/casa.json` clave `"lang"` (editada desde el selector del panel o `uxyngraphar config` / API de ajustes).
4. En el panel (solo si no existe `"lang"` en `casa.json` ni `UXYNGRAPHAR_LANG`): `navigator.language` si coincide con un locale soportado y completo.
5. En CLI (solo cuando `locales/en` esté 100 % completo): `LC_ALL` / `LANG` del sistema si coincide con locale soportado. **Nunca** dejar que `LANG=C.UTF-8` en CI rompa tests legacy: el runner de pruebas fija `UXYNGRAPHAR_LANG` explícitamente (ver §5.7).
6. **Fallback por defecto:** `es` durante Fases 1–3 (mientras `en` se completa); en Fase 4, cuando `en` alcance 100 % de paridad de claves, pasar a autodetección con fallback `en` (o `es` si se prefiere conservar default histórico — decisión explícita en ADR-0017).

### 5.3 Diseño del runtime i18n (Python + Panel JS + Instalador standalone)

| Superficie | Mecanismo exacto | Reglas anti-fallo |
|------------|------------------|-------------------|
| **Python (`motor/i18n`)** | `t(key, **params)` + `tn(key_one, key_other, count, **params)` + `set_lang(lang)` + `get_lang()`. Carga `locales/<lang>/{cli,errors,argparse}.json` bajo `<KIT_ROOT>/locales/` (con caché en memoria por `(lang, domain)`). | 1) Abrir archivos siempre con `Path.read_text(encoding="utf-8")` (cero `ResourceWarning`).<br>2) **Fallback en producción:** `lang activo → es → en → key` (jamás `KeyError` ni `FormatError` por placeholder faltante).<br>3) **Modo estricto en CI (`UXYNGRAPHAR_I18N_STRICT=1`):** lanza error ante clave faltante o placeholder desajustado.<br>4) Reemplaza `ERRNO_ES`, `JSON_ES` en `casa.py` y `TRADUCCIONES_ARGPARSE` en CLI.<br>5) Si `lang == "en"`, `traducir_argparse()` **no** parchea `argparse._` (o aplica `locales/en/argparse.json`), evitando textos en español bajo `UXYNGRAPHAR_LANG=en`. |
| **Panel HTTP (`panel.py`)** | Nuevo endpoint `GET /api/i18n?lang=<xx>` **sin requisito de cookie de sesión** (solo `_host_valido()` para `127.0.0.1`/`localhost`) que devuelve `{lang, supported, strings}` desde `locales/<lang>/panel.json` + `errors.json`. Nuevo `POST /api/settings/lang` (autenticado) que guarda `"lang"` en `casa.json`. | 1) **Por qué público en localhost:** `index.html` necesita textos traducidos **antes** de canjear `#c=...` y cuando recibe `403 code_expired` / `403 no_session`.<br>2) **Por qué endpoint y no `estatico()`:** `estatico()` restringe lecturas estrictamente a `motor/web/`; `locales/` vive fuera de `web/`.<br>3) Cumple la CSP actual (`default-src 'self'`, cero `eval`, cero inline script). |
| **Panel Web (`web/js/i18n/`)** | `initI18n()`, `t(key, vars)`, `getLocale()`, `setLocale(lang)`. Carga `/api/i18n` al arrancar `app.js`, actualiza `document.documentElement.lang` (`<html lang="...">`), traduce nodos con `data-i18n`, `data-i18n-title`, `data-i18n-aria`, `data-i18n-placeholder`. | 1) **Seguridad XSS:** `t()` devuelve texto plano y se inserta con `textContent` / `setAttribute`; prohibido inyectar valores interpolados en `innerHTML`.<br>2) **Fallback offline embebido:** `js/i18n/fallback.js` incluye las ~10 claves mínimas del overlay `#desconectado` y error de arranque, para que el panel pueda avisar al usuario aunque el servidor muera antes de responder `/api/i18n`.<br>3) Formateo con `toLocaleString(getLocale())` y `localeCompare(b, getLocale())`. |
| **Instalador standalone (`instalar-uxyngraphar.py`)** | `publicar.py` embebe en build un diccionario compacto `INSTALLER_STRINGS = {"es": {...}, "en": {...}}` generado desde `locales/{es,en}/installer.json` (y `argparse.json`), pasado por `a_ascii()` y validado con `ast.parse(codigo, feature_version=(3, 6))`. | 1) **Cero lecturas a `locales/*.json` en disco** antes de extraer el zip.<br>2) **Sintaxis Python 3.6 estricta** (sin f-strings problemáticas ni sintaxis 3.8+ ni `r"..."` con acentos).<br>3) Resuelve idioma con `UXYNGRAPHAR_LANG` → `LC_ALL`/`LANG` → `es`. |

### 5.4 Empaquetado, `publicar.py` y compatibilidad de upgrade/rollback

1. **Resolución de raíz del kit (`KIT_ROOT`):**
   - `especificacion.py`, `publicar.py`, `i18n` y `catalogo.py` resuelven `MOTOR = Path(__file__).resolve().parents[3]` y `KIT_ROOT = MOTOR.parent`.
   - Para localizar `_base`: buscar `KIT_ROOT / "governance-systems" / "_base"` y hacer fallback a `KIT_ROOT / "sistemas-de-gobernanza" / "_base"` (soporta ambos layouts durante Fase 4 y rollbacks).
   - Para localizar `locales`: buscar `KIT_ROOT / "locales"` (en repo y en zip instalado `versiones/<X.Y.Z>/locales/`).
2. **Contenido del zip `uxyngraphar-X.Y.Z.zip`:**
   - Incluye `motor/` (sin `motor/tests/` ni `motor/pruebas/` ni cachés), `governance-systems/_base/` (y shim/enlace o copia temporal si se requiere compatibilidad; ver §7 E-04), `locales/` (`es/`, `en/`, sin `locales/*/docs/` pesados si no hacen falta en runtime, o con ellos si el panel los enlaza) y **`ARCHIVOS.sha256`** (nombre congelado en `1.x`).
   - Mantiene dentro de `motor/` los archivos esperados por `comprobar_contenido()` de versiones `1.8.x`: `motor/uxyngraphar.py`, `motor/VERSION`, `motor/cli.py` (shim) y `motor/distribucion/arranque.py` (shim) durante toda la serie `1.x`.
3. **Compatibilidad bidireccional en `arranque_activar.py` / `arranque_descarga_versiones.py`:**
   - **Upgrade (`1.8.x` → `1.9.x`):** `herramienta.py` de `1.8.x` descarga `instalar-uxyngraphar.py` de la release nueva y lo llama con `--consola`, `--sin-path`, `--reparar`, `--version`, `UXYNGRAPHAR_CONSOLA=1`, `UXYNGRAPHAR_SIN_ACCESOS=1`. El instalador nuevo DEBE aceptar todos esos flags y variables ES.
   - **Rollback (`1.9.x` → `1.8.x` con `uxyngraphar use 1.8.3` / `usar anterior`):** `activar_version()` y `comprobar_contenido()` del motor nuevo operan sobre la carpeta de `1.8.3` ya en disco -> deben aceptar tanto `motor/distribution/bootstrap.py` como `motor/distribucion/arranque.py`, y ejecutar `_casa migrar` (que funciona en **ambas** versiones porque `1.9.x` mantiene el alias `_casa migrar`) y `_autocomprobar` (que funciona en ambas porque `1.9.x` mantiene `_autocomprobar` devolviendo `"ok " + version`).
4. **Handoff de panel ya abierto entre versiones:**
   - `panel_abierto()` y `url_con_codigo()` prueban primero `GET /api/session` / `POST /api/code` y en `404` hacen fallback a `GET /api/sesion` / `POST /api/codigo`.
   - `panel.json` conserva la clave `puerto` (o lee `port ?? puerto`) y `COOKIE = "uxyn_sesion"` **no se renombra** en `1.x`.
   - `api.js` detecta tanto `welcome=1` como `bienvenida=1` en `location.hash`.

### 5.5 Política de `localStorage` y `sessionStorage` en el panel

Las ~10 claves existentes (`uxyn-flujos-*`, `uxyn-editor-previa`, `TRAS_ACTUALIZAR`, estado de creador, ausentes, archivados, árbol plegado, preferencias de proyectos) **se mantienen o usan lectura dual** (`localStorage.getItem(enKey) ?? localStorage.getItem(esKey)` con migración silenciosa al escribir) para no perder estado del usuario ni romper el banner post-actualización tras recargar el panel.

### 5.6 Estrategia de shims internos y módulos partidos (`path_motor.py`)

- Todo shim temporal ES en la raíz del motor (`catalogo.py`, `nucleo.py`, `remoto.py`, etc.) **DEBE usar `path_motor.enlazar(nombre, canonico)`** (nunca `from catalog import *` simple), para que los monkeypatches de los 48 archivos de tests (`remoto._caido_hasta = 0`, `repo._colocar = ...`, `unittest.mock.patch`) sigan impactando en el módulo canónico.
- Antes de renombrar cualquier módulo partido bajo `modules/**` que use `globals().update(...)` o reexportes tardíos (donde `ruff` ignora `F821`/`F811`), auditar y listar explícitamente sus símbolos compartidos y ejecutar `python3 motor/uxyngraphar.py _autocomprobar` (manteniendo `MODULOS` actualizado en `uxyngraphar.py`).
- Eliminar comparaciones frágiles por string de nombre de clase (`type(e).__name__ == "AgenteError"` en `rutas_panel_ayudas.py:77`) reemplazándolas por `isinstance` o propiedad explícita antes de renombrar clases.

### 5.7 Estrategia de pruebas y cobertura (`SUELO = 69%`)

- **Aislamiento de idioma en tests:** fijar `UXYNGRAPHAR_LANG=es` en el bootstrap de tests (`_rutas.py` / `probar`) para los 48 tests existentes durante Fases 1–3, evitando fallos masivos si el runner tiene `LANG=en_US.UTF-8` o `C.UTF-8`.
- **Migración de aserciones:** todo test nuevo aserta por **código de error estable**, **clave/estructura JSON** y **código de salida**, nunca por prosa literal localizada.
- **Suite i18n obligatoria (`test_i18n.py`):**
  1. Paridad de claves exacta entre `locales/es/*.json` y `locales/en/*.json` (falla en CI si sobra o falta una clave).
  2. Paridad de placeholders `{var}` entre todos los locales para cada clave (evita `KeyError` al interpolar en otro idioma).
  3. Escaneo estático de claves `t("...")` en Python y JS: toda clave usada existe en `locales/es` y `locales/en`.
  4. Pruebas con `UXYNGRAPHAR_LANG=es` y `UXYNGRAPHAR_LANG=en` (incluyendo CLI `--help`, `argparse`, `casa.mensaje_de_error`, `GET /api/i18n`, errores HTTP del panel).
  5. Test de paridad de alias (CLI EN vs ES, API EN vs ES, MCP EN vs ES, Env EN vs ES).
  6. Test de instalador standalone en Python 3.6 AST + ASCII puro + ejecución sin carpeta `locales/` al lado.
- **Suelo de cobertura (`cobertura.py`):** mantener `>= 69%` branch coverage en cada PR (cubriendo `i18n/`, tablas de alias y shims con tests parametrizados). Actualizar `pyproject.toml` (`omit = ["motor/tests/*", "motor/pruebas/*"]`) cuando se renombre `pruebas/` → `tests/`.

### 5.8 Gobernanza interna del repo `uxyngraphar-kit`

El propio repo tiene 9 sistemas instalados en `.uxyngraphar/` en modo `secuencia`. Antes y durante la ejecución:

1. **`instrucciones-aprobadas`:** crear y hacer aprobar por la persona una nueva instrucción `INS-YYYYMMDD-code-en-i18n` que sustituya el diferimiento de `INS-20261202-adopcion-kit-en`.
2. **`calidad-de-codigo` (`limite_lineas: 350`):** las tablas de mapeo de alias (`api_aliases.py`, `cli_aliases.py`, `mcp_aliases.py`, `env_aliases.py`) **deben ser módulos dedicados < 350 líneas**, nunca incrustadas en `cli_analizador.py` o `rutas_panel_tablas.py`.
3. **`idiomas-del-codigo` (`idioma_codigo: en`, `ascii_estricto: true`):** `idiomas.py` verifica ASCII estricto en nombres de archivo e identificadores (AST). Los shims/alias ASCII (`instalar`, `catalogo`) pasan el check automático, pero **ningún** nombre de archivo, función, clase o variable puede llevar tildes ni `ñ` (`español`, `año`, `tamaño`, `contraseña`).
4. **Actualización sincronizada de `ajustes.uxyn.json` (con confirmación humana):** al mover `spanish/motor` → `motor/`, `pruebas/` → `tests/` y `web/fuentes/` → `web/fonts/`, actualizar `raices` y `excluir` en los **tres** ajustes a la vez:
   - `.uxyngraphar/trabajo/idiomas-del-codigo/ajustes.uxyn.json`
   - `.uxyngraphar/trabajo/calidad-de-codigo/ajustes.uxyn.json`
   - `.uxyngraphar/trabajo/documentacion-espejo/ajustes.uxyn.json`
   - y actualizar `.uxyngraphar/trabajo/arquitectura-monolitica-por-capas/ARQUITECTURA.md` + `motor/ARQUITECTURA.md`.

### 5.9 Secuencia de seguridad para `UXYNGRAPHAR_HUMANO` → `UXYNGRAPHAR_HUMAN`

> [!CAUTION]
> **Riesgo de escalada de privilegios / bypass de gobernanza:** hoy `.claude/settings.json` en los proyectos adoptados solo niega `Bash(UXYNGRAPHAR_HUMANO=1:*)` y `Bash(export UXYNGRAPHAR_HUMANO:*)`. Si el motor o `_base` acepta `UXYNGRAPHAR_HUMAN=1` antes de que las reglas `deny` bloqueen ambas variables, **un agente de IA en un proyecto existente puede saltarse todas las acciones “Solo una persona” pasando `UXYNGRAPHAR_HUMAN=1`**.

**Regla cerrada (orden obligatorio):**
1. **Primero (Fase 1 / PR temprano):** actualizar `protecciones.py` para emitir reglas `deny` que bloqueen **AMBAS** variables (`UXYNGRAPHAR_HUMANO` y `UXYNGRAPHAR_HUMAN`) y que `_conocidas()` reconozca ambas al regenerar/desinstalar. Actualizar también `generar.py` (`AGENTS.md`/`CLAUDE.md`/`AGENTES.md`).
2. **Solo después (Fase 3 / tras propagar protecciones o con política explícita):** habilitar la lectura de `UXYNGRAPHAR_HUMAN=1` en el motor — **y exigir** que `UXYNGRAPHAR_HUMAN=1` solo se acepte en proyectos cuyo `.claude/settings.json` ya incluya la regla deny para `UXYNGRAPHAR_HUMAN` (o bien mantener `UXYNGRAPHAR_HUMANO` como único token de acreditación humana durante todo protocolo v1 y renombrarlo recién en protocolo v2). **Recomendación segura:** mantener `UXYNGRAPHAR_HUMANO` como único valor aceptado en `uxyn_base.py` durante v1.x mientras `protecciones.py` ya bloquea preventiva y simultáneamente ambas variables.

---

## 6. Mapeos canónicos completos (ES → EN) + política de alias

Convención: **canónico = inglés**; durante toda la serie `1.x` el servidor/CLI/MCP/env aceptan el alias ES.

### 6.1 Variables de entorno `UXYNGRAPHAR_*` (inventario completo: 26 variables)

Helper único `env_get(canonical, legacy=None, default="")`: si existe la variable EN (no vacía) gana; si no, lee el alias ES.

| Hoy (ES / actual) | Canónico (EN) | Notas / Impacto colateral |
|-------------------|---------------|---------------------------|
| *(nueva)* | `UXYNGRAPHAR_LANG` | Idioma activo (`es`, `en`, …). |
| *(nueva)* | `UXYNGRAPHAR_I18N_STRICT` | Solo CI/dev: falla ante clave/placeholder faltante. |
| *(nueva)* | `UXYNGRAPHAR_MCP_LEGACY_TOOLS` | Opt-in (`1`): expone también alias ES en MCP `tools/list`. |
| `UXYNGRAPHAR_HOME` | `UXYNGRAPHAR_HOME` | Sin cambio. |
| `UXYNGRAPHAR_BIN` | `UXYNGRAPHAR_BIN` | Sin cambio. |
| `UXYNGRAPHAR_TOKEN` | `UXYNGRAPHAR_TOKEN` | Sin cambio. |
| `UXYNGRAPHAR_WEB` | `UXYNGRAPHAR_WEB` | Sin cambio. |
| `UXYNGRAPHAR_PANEL_TOKEN` | `UXYNGRAPHAR_PANEL_TOKEN` | Sin cambio. |
| `UXYNGRAPHAR_GITHUB_API` | `UXYNGRAPHAR_GITHUB_API` | Sin cambio. |
| `UXYNGRAPHAR_GITHUB_TOKEN` | `UXYNGRAPHAR_GITHUB_TOKEN` | Sin cambio. |
| `UXYNGRAPHAR_LMSTUDIO_URL` | `UXYNGRAPHAR_LMSTUDIO_URL` | Sin cambio. |
| `UXYNGRAPHAR_OLLAMA_URL` | `UXYNGRAPHAR_OLLAMA_URL` | Sin cambio. |
| `UXYNGRAPHAR_CATALOGO` | `UXYNGRAPHAR_CATALOG` | Usada por `uxyngraphar-backend` (`kit-cli.protocol.ts`) → mantener alias obligatorio. |
| `UXYNGRAPHAR_SIN_RED` | `UXYNGRAPHAR_OFFLINE` | Usada por `uxyngraphar-backend` → mantener alias obligatorio. |
| `UXYNGRAPHAR_CONSOLA` | `UXYNGRAPHAR_CONSOLE` | Usada por `publicar.yml`, `herramienta.py` y workflows CI de usuarios → alias obligatorio. |
| `UXYNGRAPHAR_SIN_ACCESOS` | `UXYNGRAPHAR_NO_SHORTCUTS` | Usada por `publicar.yml`, `herramienta.py` y workflows CI de usuarios → alias obligatorio. |
| `UXYNGRAPHAR_SIN_PATH` | `UXYNGRAPHAR_NO_PATH` | Usada por `publicar.yml` y workflows CI de usuarios → alias obligatorio. |
| `UXYNGRAPHAR_SIN_FIRMA` | `UXYNGRAPHAR_NO_SIGNATURE` | Instalador standalone. |
| `UXYNGRAPHAR_SIN_INTEGRACION` | `UXYNGRAPHAR_NO_INTEGRATION` | `integracion.py` opt-out. |
| `UXYNGRAPHAR_SIN_RESPALDO_AUTO` | `UXYNGRAPHAR_NO_AUTO_BACKUP` | Respaldo GitHub automático. |
| `UXYNGRAPHAR_HUMANO` | `UXYNGRAPHAR_HUMAN` | **CRÍTICO SEGURIDAD (§5.9):** `protecciones.py` debe denegar ambas ANTES de aceptar `UXYNGRAPHAR_HUMAN`. |
| `UXYNGRAPHAR_AGENTE` | `UXYNGRAPHAR_AGENT` | Agente activo. |
| `UXYNGRAPHAR_INICIO_AGENTES` | `UXYNGRAPHAR_AGENTS_HOME` | `conexiones.py` (usado en tests). |
| `UXYNGRAPHAR_LANZADOR` | `UXYNGRAPHAR_LAUNCHER` | Escrito por el lanzador instalado `~/.local/bin/uxyngraphar` → alias obligatorio. |
| `UXYNGRAPHAR_PANEL_SESION` | `UXYNGRAPHAR_PANEL_SESSION` | Sesión web del panel. |
| `UXYNGRAPHAR_PROYECTO` | `UXYNGRAPHAR_PROJECT` | Raíz de proyecto para MCP/CLI. |
| `UXYNGRAPHAR_SERVIDOR` | `UXYNGRAPHAR_SERVER` | URL de API remota. |
| `UXYNGRAPHAR_URL_BASE` | `UXYNGRAPHAR_BASE_URL` | URL base de descarga de releases. |
| `UXYNGRAPHAR_UXYN_SIN_STREAM` | `UXYNGRAPHAR_UXYN_NO_STREAM` | Desactiva streaming del agente uxyn. |

### 6.2 CLI — herramienta (self-management) e instalador standalone

| Hoy (ES) | Canónico (EN) | Sub-acciones / flags clave |
|----------|---------------|----------------------------|
| `autoactualizar` | `self-update` | `--version`, `--repair` (`--reparar`) |
| `usar <v\|anterior>` | `use <v\|previous>` | Aceptar `previous` y `anterior` |
| `reparar` | `repair` | `--projects` (`--proyectos`), `--no-download` (`--sin-descargar`) |
| `desinstalar` | `uninstall` | `--scope all\|tool\|projects\|shortcuts` (`--alcance todo\|herramienta\|proyectos\|accesos`), `--projects` (`--proyectos`), `--with-work` (`--con-trabajo`), `--with-catalog` (`--con-catalogo`), `--dry-run` (`--simular`), `--yes` (`--si`) |
| `ayuda` | `help` | Además de `-h` / `--help` |
| `version` | `version` | Salida mantiene `"uxyngraphar X.Y.Z"` (parseada por CI e instalador). Con args: `version <id> major\|minor\|patch` (alias `mayor\|menor\|parche`), `--note` (`--nota`) |
| `_autocomprobar` | `_self-check` | **Alias permanente en `1.x`**; salida mantiene `"ok X.Y.Z"` |
| `_casa migrar` | `_home migrate` | **Alias permanente en `1.x`** (requerido por rollback `usar 1.8.x`) |
| *Instalador standalone* | `instalar-uxyngraphar.py` (+ opcional `install-uxyngraphar.py`) | `--version`, `--no-path` (`--sin-path`), `--console` (`--consola`), `--no-signature` (`--sin-firma`), `--shortcuts menu,desktop,taskbar` (`--accesos menu,escritorio,barra`), `--no-shortcuts` (`--sin-accesos`), `--repair` (`--reparar`) |

### 6.3 CLI — subcomandos de producto, sub-acciones y `choices=`

> **Regla de implementación `argparse`:** (1) Normalizar `args.cmd` con un mapa `CLI_COMMAND_ALIASES` antes del dispatch (porque `add_parser(..., aliases=[...])` devuelve el alias literal, no el canónico). (2) Para `choices=` traducidos, usar un normalizador `type=choice_normalizer(canonical_map)` en lugar de `choices=` crudo, de modo que ambos idiomas se acepten y el handler reciba siempre el valor canónico. (3) `completado.py` (`completion`) filtra los alias ES para emitir solo comandos canónicos EN y actualiza `CON_IDS` y `"help"`.

| Hoy (ES) | Canónico (EN) | Sub-acciones / `choices=` y flags específicos (EN + alias ES) |
|----------|---------------|--------------------------------------------------------------|
| `catalogo` | `catalog` | — |
| `sincronizar-comun` | `sync-shared` | — |
| `crear` | `create` | `--title` (`--titulo`), `--description` (`--descripcion`), `--family` (`--familia`), `--pieces` (`--piezas`), `--json` |
| `importar` | `import` | `--id`, `--title` (`--titulo`), `--family` (`--familia`), `--mode auto\|create\|adapt` (`--modo auto\|crear\|adaptar`), `--check` (`--comprobar`), `--json` |
| `generar` | `generate` | Subs: `template` (`plantilla`), `from` (`desde` + `--apply`/`--aplicar`), `pending` (`pendientes`), `--json` |
| `nomenclatura` | `naming` | Sub: `migrate` (`migrar`), `--repo`, `--apply` (`--aplicar`) |
| `validar` | `validate` | `--completeness` (`--completitud`), `--implemented` (`--implementado`), `--json` |
| `pieza` | `piece` | Sub: `add\|remove` (`agregar\|quitar`) `<pieza>` *(nombres de piezas estándar de protocolo v1 congelados en `1.x`)*; añadir `--json` opcional para migrar `uxyngraphar-backend` fuera del parseo de `pendiente:` |
| `extension` | `extension` | Sub: `declare` (`declarar`), `--json` |
| `indice-sistema` | `system-index` | — |
| `mis-sistemas` | `my-systems` | `--json` |
| `eliminar` | `delete` | `--yes` (`--si`) |
| `papelera` | `trash` | Sub: `show\|empty` (`ver\|vaciar`), `--yes` (`--si`), `--json` |
| `restaurar` | `restore` | — |
| `duplicar` | `duplicate` | `--title` (`--titulo`) |
| `renombrar` | `rename` | `--title` (`--titulo`) |
| `archivar` | `archive` | — |
| `desarchivar` | `unarchive` | — |
| `construir` | `build` | `--all` (`--todos`), `--out` / `--dest` (`--destino`) |
| `empaquetar` | `pack` | `--all` (`--todos`), `--out` / `--dest` (`--destino`) |
| `buscar` | `search` | `--family` (`--familia`), `--json` |
| `info` | `info` | `--json` |
| `traer` | `fetch` | — |
| `publicar` | `publish` | `--all` (`--todos`), `--dry-run` (`--simular`) |
| `sesion` | `session` | Sub: `save\|delete\|show` (`guardar\|borrar\|ver`), `--json` |
| `iniciar-sesion` | `login` | `--device` (`--equipo`), `--no-open` (`--no-abrir`) |
| `cerrar-sesion` | `logout` | — |
| `sincronizar` | `sync` | `--json` |
| `cache` | `cache` | Sub: `clear` (`limpiar`) |
| `reportar` | `report` | `--type issue\|improvement\|question` (`--tipo problema\|mejora\|duda`), `--text` (`--texto`), `--improvement` (`--mejora`), `--repo`, `--yes` (`--si`), `--dry-run` (`--simular`), `--json` |
| `creador` | `creator` | Subs: `drafts` (`borradores`), `pull\|push` (`bajar\|subir` + `--keep web\|local` / `--conservar`), `models` (`modelos`), `validate` (`validar`), `new` (`nuevo`), `from-spec` (`desde-spec`), `pack` (`empaquetar`), `--dir`, `--dest` (`--destino`), `--json` |
| `andamiar` | `scaffold` | `--name` (`--nombre`), `--repo`, `--apply` (`--aplicar`) |
| `proyectos` | `projects` | Sub: `add\|remove\|scan` (`agregar\|quitar\|buscar`), `--all` (`--todo`), `--yes` (`--si`) |
| `flujos-guardados` | `saved-flows` | Sub: `save\|apply\|delete\|export\|import\|publish\|fetch` (`guardar\|aplicar\|borrar\|exportar\|importar\|publicar\|traer`), `--dry-run` (`--simular`), `--repo`, `--description` (`--descripcion`) |
| `accesos` | `shortcuts` | Tipos `menu,desktop,taskbar` (`menu,escritorio,barra`), `--remove` (`--quitar`) |
| `grupos` | `groups` | Sub: `save\|delete\|update\|verify\|matrix\|apply-flow` (`guardar\|borrar\|actualizar\|verificar\|matriz\|aplicar-flujo`), `--json` |
| `completado` | `completion` | `bash\|zsh\|fish\|powershell` |
| `diagnostico` | `diagnostics` | `--json`, `--anonymize` (`--anonimizar`), `--offline` (`--sin-red`) |
| `integracion` | `integration` | Sub: `add\|remove` (`agregar\|quitar`) `workflow\|precommit`, `--repo` |
| `instalar` | `install` | `--repo`, `--base` |
| `actualizar` | `update` | `--repo`, `--force` (`--forzar`) |
| `quitar` | `remove` | `--repo`, `--with-work` (`--con-trabajo`) |
| `estado` | `status` | `--repo` |
| `verificar` | `verify` | `--repo`, `--seconds` (`--segundos`), `--format text\|json` (`--formato texto\|json`), `--jobs` (`--trabajos`) |
| `indice` | `index` | `--repo` |
| `flujo` | `flow` | Sub: `list-presets\|save-as\|activate\|delete` (`listar-presets\|guardar-como\|activar\|borrar`), `--repo`, `--description` (`--descripcion`), `--mode` (`--modo`), `--read` (`--leer`), `--work-with` (`--trabajar-con`), `--sequence` (`--secuencia`) |
| `retirar` | `detach` | `--repo`, `--with-work` (`--con-trabajo`) |
| `deshacer` | `undo` | `--repo`, `--list` (`--lista`), `--backup` (`--respaldo`) |
| `mcp` | `mcp` | — |
| `conexiones` | `connections` | Sub: `show\|connect\|disconnect` (`ver\|conectar\|desconectar`) |
| `git` | `git` | Sub: `show\|ignore\|track` (`ver\|ignorar\|subir`), `--repo`, `--untrack` (`--dejar-de-seguir`) |
| `respaldo` | `backup` | Sub: `show\|token\|configure\|test\|now\|remove\|if-due` (`ver\|token\|configurar\|probar\|ahora\|quitar\|si-toca`), `--system` (`--sistema`), `--repo`, `--frequency change\|daily\|weekly\|manual` (`--frecuencia cambio\|diaria\|semanal\|manual`), `--branch` (`--rama`) |
| `panel` | `panel` | `--port` (`--puerto`), `--no-open` (`--no-abrir`), `--background` (`--fondo`), `--keep-alive` (`--mantener`), `--close` (`--cerrar`), `--welcome` (`--bienvenida`) |

### 6.4 MCP tools, prompts, argumentos y confirmación humana

> **Política `tools/list` vs `tools/call` (crítica para contexto de LLMs):**
> - Por defecto, `tools/list` y `prompts/list` exponen **solo las 21 tools y 2 prompts canónicos en inglés** (evita duplicar a 42 tools y confundir al modelo o inflar tokens).
> - `tools/call` y `prompts/get` aceptan **tanto nombres y argumentos EN como ES** mediante `mcp_aliases.py` (normalización previa al handler).
> - Si un cliente MCP estricto rechaza invocar tools no listadas y depende temporalmente de prompts antiguos ES, puede activar `UXYNGRAPHAR_MCP_LEGACY_TOOLS=1` (opt-in) para exponer también los alias ES en `tools/list`.
> - En el **mismo PR** que cambia `tools/list` a EN se actualizan `generar.py` (`BLOQUE`), `mcp_guide` y los skills de `motor/skills/`.

| Hoy (ES) | Canónico (EN) | Capa (`layer`) | Frase de confirmación (EN canónica; acepta alias ES) |
|----------|---------------|----------------|------------------------------------------------------|
| `buscar_sistemas` | `search_systems` | `read` (`lectura`) | — |
| `sistemas_del_proyecto` | `project_systems` | `read` | — |
| `verificar_integridad` | `verify_integrity` | `core_query` (`consulta_nucleo`) | — |
| `leer_sistema` | `read_system` | `read` | — |
| `flujo` | `flow` | `read` | — |
| `permisos_del_sistema` | `system_permissions` | `read` | — |
| `estado_proyecto` | `project_status` | `core_query` | — |
| `alertas` | `alerts` | `core_query` | — |
| `leer_indice` | `read_index` | `read` | — |
| `listar_piezas_sistema` | `list_system_pieces` | `read` | — |
| `leer_pieza` | `read_piece` | `read` | — |
| `memorias_vigentes` | `active_memories` | `read` | — |
| `diagnostico` | `diagnostics` | `core_query` | — |
| `guia_mcp` | `mcp_guide` | `read` | — |
| `instalar_sistema` | `install_system` | `write` (`escritura`) | `INSTALL <ids>` *(acepta `INSTALAR <ids>`)* |
| `actualizar_sistema` | `update_system` | `write` | `UPDATE <ids\|ALL>[;FORCE]` *(acepta `ACTUALIZAR <ids\|TODOS>[;FORZAR]`)* |
| `quitar_sistema` | `remove_system` | `write` | `REMOVE <id>[;WORK]` *(acepta `QUITAR <id>[;TRABAJO]`)* |
| `reparar_proyecto` | `repair_project` | `write` | `REPAIR` *(acepta `REPARAR`)* |
| `cambiar_flujo` | `change_flow` | `write` | `CHANGE_FLOW <fields>` *(acepta `CAMBIAR_FLUJO <campos>`)* |
| `regenerar_indice` | `regenerate_index` | `write` | `REGENERATE_INDEX` *(acepta `REGENERAR_INDICE`)* |
| `marcar_alertas_vistas` | `mark_alerts_seen` | `write` | `MARK_ALERTS` *(acepta `MARCAR_ALERTAS`)* |

**Prompts MCP:** `conectar_proyecto` → `connect_project`, `revisar_integridad` → `review_integrity`.  
**Argumentos MCP (todos los usados, incluyendo confirmación humana):** `texto`→`text`, `limite`→`limit`, `piezas`→`pieces`, `ruta`→`path`, `solo_no_vistas`→`unseen_only`, `ids`→`ids`, `id`→`id`, `base`→`base`, `forzar`→`force`, `con_trabajo`→`with_work`, `leer_por_defecto`→`read_by_default`, `trabajar_con`→`work_with`, `secuencia`→`sequence`, `modo`→`mode`, **`confirmado_por_persona`→`confirmed_by_human`**, **`frase_confirmacion`→`confirmation_phrase`**.  
**Regla de frase de confirmación:** la frase requerida es siempre **independiente del idioma de UI** (canónica EN, aceptando alias ES) para que cambiar el idioma no rompa el flujo de confirmación de 2 pasos.

### 6.5 Códigos de error y acciones de API (inventario completo: `rutas_panel_ayudas.py` + `panel.py`)

| Origen | Hoy (ES) | Canónico (EN) | Acción hoy → canónica |
|--------|----------|---------------|-----------------------|
| `rutas_panel_ayudas.py` | `campo_obligatorio` | `required_field` | — |
| `rutas_panel_ayudas.py` | `proyecto_no_registrado` | `project_not_registered` | `registrar` → `register` |
| `rutas_panel_ayudas.py` | `falta_confirmacion` | `confirmation_required` | `confirmar` → `confirm` |
| `rutas_panel_ayudas.py` | `proyecto_ocupado` | `project_busy` | `reintentar` → `retry` |
| `rutas_panel_ayudas.py` | `de_pago` | `paid_feature` | `comprar` → `purchase` |
| `rutas_panel_ayudas.py` | `no_encontrado` | `not_found` | — |
| `rutas_panel_ayudas.py` | `ya_existe` | `already_exists` | — |
| `rutas_panel_ayudas.py` | `pedido_invalido` | `invalid_request` | — |
| `rutas_panel_ayudas.py` | `sin_sesion_cuenta` | `account_session_required` | `iniciar_sesion` → `login` |
| `rutas_panel_ayudas.py` | `sin_permiso` | `forbidden` | — |
| `rutas_panel_ayudas.py` | `ajustes_claude_invalidos` | `invalid_claude_settings` | `corregir_ajustes` → `fix_settings` |
| `rutas_panel_ayudas.py` | `uxyn_sin_ia` / `uxyn_*` | `uxyn_no_ai` *(o mantener sufijo mapeado desde `SIN_IA\|LIMITE\|PROVEEDOR\|SOLICITUD\|INTERNO`)* | `configurar_ia` → `configure_ai`, `reintentar` → `retry` |
| `panel.py` (auth) | `codigo_caducado` | `code_expired` | `abrir_de_nuevo` → `reopen` |
| `panel.py` (auth) | `sin_sesion` | `no_session` | `abrir_de_nuevo` → `reopen` |
| `panel.py` (dispatch) | `ruta_desconocida` | `unknown_route` | — |
| `panel.py` (500) | `error_interno` | `internal_error` | `ver_registro` → `view_log` |
| `panel.py` (HTTP) | `host_no_permitido` | `host_not_allowed` | — |
| `panel.py` (HTTP) | `origen_no_permitido` | `origin_not_allowed` | — |
| `panel.py` (HTTP) | `content_length_invalido` | `invalid_content_length` | — |
| `panel.py` (HTTP) | `json_invalido` | `invalid_json` | — |
| `panel.py` (`ERRORES_HTTP`) | `metodo_no_permitido` | `method_not_allowed` | — |
| `panel.py` (`ERRORES_HTTP`) | `tiempo_agotado` | `request_timeout` | — |
| `panel.py` (`ERRORES_HTTP`) | `pedido_demasiado_grande` | `payload_too_large` | — |
| `panel.py` (`ERRORES_HTTP`) | `ruta_demasiado_larga` | `uri_too_long` | — |
| `panel.py` (`ERRORES_HTTP`) | `cabeceras_demasiado_grandes` | `headers_too_large` | — |
| `panel.py` (`ERRORES_HTTP`) | `version_http_no_admitida` | `http_version_not_supported` | — |
| `panel.py` (`send_error`) | `error_http` | `http_error` | — |

**Envelope de error:** migrar `{"error": {"codigo", "mensaje", "accion"}}` → `{"error": {"code", "message", "action"}}` de forma atómica servidor + `api.js` (durante la transición o si hay consumidores externos, `api.js` lee `e.code || e.codigo`, `e.message || e.mensaje`, `e.action || e.accion`).

### 6.6 Rutas panel `/api/*` (incluyendo rutas propias de `panel.py` y reglas de dispatch)

> **Invariantes críticos en `panel.py`:**
> 1. `normalize_api_path(raw_path)` (usando `api_aliases.py`) **DEBE ejecutarse en `do_POST()` antes del chequeo `MAX_CUERPO_IMPORTAR`** (`28 MB` para `/api/catalog/import`), **y al principio de `_api()` antes de `/api/redeem`, `_autorizado()`, `propias`, `AUDITADAS`, `GET`/`POST` y el cierre post-desinstalación** (`ruta == "/api/tool/uninstall"`).
> 2. **Payloads JSON de las ~144 rutas:** `API_ALIASES` solo reescribe URLs, **no** cuerpos JSON. Por tanto, cualquier cambio de nombres de campo en request/response de una ruta del panel se hace en el **mismo PR** en servidor y vista JS (o aceptando ambas claves en servidor si la ruta la usa el CLI/handoff).
> 3. Añadir rutas nuevas de i18n: `GET /api/i18n` (pública en `127.0.0.1` sin cookie) y `POST /api/settings/lang` (autenticada).

| Hoy (ES) | Canónico (EN) | Notas especiales |
|----------|---------------|------------------|
| `/api/canjear` | `/api/redeem` | Pre-auth en `_api()`; aceptar `{code}` y `{codigo}`. |
| `/api/sesion` | `/api/session` | Ruta propia + handoff `panel_abierto()` (fallback ES en 404). |
| `/api/codigo` | `/api/code` | Ruta propia + handoff `url_con_codigo()` (fallback ES en 404). |
| `/api/latido` | `/api/heartbeat` | Ruta propia silenciosa en `registro.js` (`debeOmitirRuta`). |
| `/api/cerrar` | `/api/close` | Ruta propia. |
| `/api/reiniciar` | `/api/restart` | Ruta propia. |
| `/api/cuenta` (+ `/cerrar`, `/consultar`, `/iniciar`) | `/api/account` (+ `/logout`, `/lookup`, `/login`) | — |
| `/api/biblioteca` (+ `/sincronizar`) | `/api/library` (+ `/sync`) | — |
| `/api/bienvenida` | `/api/welcome` | — |
| `/api/catalogo/*` | `/api/catalog/*` | **`/api/catalog/import`** hereda límite `MAX_CUERPO_IMPORTAR` (28 MB) en `do_POST()`. |
| `/api/anotaciones` | `/api/annotations` | — |
| `/api/avisos` | `/api/notices` | — |
| `/api/conectar` | `/api/connect` | — |
| `/api/conexiones/*` | `/api/connections/*` | — |
| `/api/creador/*` | `/api/creator/*` | `draft`, `drafts`, `chat`, `improve`, `models`, `review`, `upload`, `download`, … |
| `/api/diagnostico` | `/api/diagnostics` | — |
| `/api/flujos/*` | `/api/flows/*` | — |
| `/api/grupos/*` | `/api/groups/*` | — |
| `/api/herramienta/*` | `/api/tool/*` | **`/api/tool/uninstall`** dispara `srv.cerrar()` aceptando `dry_run`/`simular` y `scope`/`alcance` en `("all", "tool", "todo", "herramienta", None)`. |
| `/api/historial` | `/api/history` | — |
| `/api/ia/suscripciones` | `/api/ai/subscriptions` | — |
| `/api/mis-sistemas/*` | `/api/my-systems/*` | — |
| `/api/organizacion` | `/api/organization` | — |
| `/api/proyectos/*` | `/api/projects/*` | `api.js` L90 llama `/api/projects/add` tras acción `register`. |
| `/api/registros` | `/api/logs` | — |
| `/api/reportes/*` | `/api/reports/*` | — |
| `/api/repo/*` | `/api/repo/*` | `undo`, `uninstall`/`detach`, `status`, `flow`, `install`, `integration`, `memories`, `naming`, `remove`, `backups`, `verify`, `system/*`, `git`. |
| `/api/sistemas/buscar`, `/api/sistemas/traer` | `/api/systems/search`, `/api/systems/fetch` | — |
| `/api/agente/*` | `/api/agent/*` | Si se mantienen. |
| `/api/mcp`, `/api/github/*` | `/api/mcp`, `/api/github/*` | Traducir sub-segmentos (`guardar`→`save`, `quitar`→`remove`, `respaldar`→`backup`). |

### 6.7 Módulos / carpetas Python y Panel JS

- **Carpetas Python:** `modules/catalogo` → `modules/catalog`, `modules/distribucion` → `modules/distribution`, `modules/equipo` → `modules/device`, `modules/{panel,cli,repo}` sin cambio, `fachadas` → `facades`, `pruebas` → `tests`, `distribucion/` → `distribution/` (con shim `distribucion/arranque.py` en `1.x`), `web/js/vistas` → `web/js/views`, `web/fuentes` → `web/fonts`.
- **Shims planos (`path_motor.enlazar`):** `catalogo.py`→`catalog.py`, `nucleo.py`→`core.py`, `desinstalacion.py`→`uninstall.py`, `reparacion.py`→`repair.py`, `protecciones.py`→`protections.py`, `especificacion.py`→`specification.py`, `flujos_guardados.py`→`saved_flows.py`, `mis_sistemas.py`→`my_systems.py`, `quitar_proyecto.py`→`remove_project.py`, `respaldo_github.py`→`github_backup.py`, `publicacion.py`→`publishing.py`, `anotaciones.py`→`annotations.py`, `organizacion.py`→`organization.py`, `vocabulario.py`→`vocabulary.py`, `andamiaje.py`→`scaffolding.py`, `entrada.py`→`entry.py`, `casa.py`→`kit_home.py`, `transaccion.py`→`transaction.py`, `integracion.py`→`integration.py`, `diagnostico.py`→`diagnostics.py`, `creador.py`→`creator.py`, `conexiones.py`→`connections.py`, `memorias_repo.py`→`repo_memories.py`, `git_ignorar.py`→`git_ignore.py`, `herramientas_mcp*.py`→`mcp_tools*.py`, `rutas_panel*.py`→`panel_routes*.py`, `registros_panel.py`→`panel_logs.py`, `ia_local.py`→`local_ai.py`.
- **Rutas hash del panel (con alias ES → EN en el router):** `inicio`→`home`, `mis-sistemas`/`sistemas`→`my-systems`/`systems`, `proyectos`→`projects`, `flujos`→`flows`, `creador`/`taller`→`creator`/`workshop`, `conexiones`/`agentes`→`connections`/`agents`, `conectar`→`connect`, `cuenta`→`account`, `herramienta`→`tool`, `bienvenida`→`welcome`, `revision`→`review`, `editor`, `logs`, `mcp`.

### 6.8 `flujo.uxyn.json` y presets (migración segura sin romper equipos mixtos)

**Esquema completo (incluyendo campos y valores enum omitidos en la versión anterior):**

| Clave ES | Clave EN | Valores ES → EN |
|----------|----------|-----------------|
| `formato` | `format` | `1` (o `2` al activar escritura EN) |
| `modo` | `mode` | `manual`→`manual`, `leer_por_defecto`→`read_by_default`, `trabajar_con`→`work_with`, `secuencia`→`sequence` |
| `leer_por_defecto` | `read_by_default` | `list[str]` |
| `trabajar_con` | `work_with` | `str \| null` |
| `secuencia` | `sequence` | `list[str]` |
| `conflictos` | `conflicts` | `preguntar`→`ask` |
| `preset` | `preset` | `str \| null` |

**Regla anti-corrupción en equipos mixtos y Git (reemplaza la reescritura silenciosa al abrir):**
1. **Nunca reescribir `flujo.uxyn.json` al abrir un proyecto** (ensucia `git status`, dispara falsas alertas `flujo_cambiado_fuera` y rompe a compañeros en `1.8.x` si se commitea).
2. **En `1.9.x` (Paso A):** implementar lectura dual normalizada (acepta claves y valores ES y EN tanto en `.uxyngraphar/flujo.uxyn.json` como en presets `.uxyngraphar/flujos/*.json` y `~/.uxyngraphar/flujos/*.json`), pero **seguir escribiendo formato ES v1 por defecto** hasta que toda la base soporte lectura dual.
3. **Migración explícita (Paso B, cuando se active escritura EN):** solo bajo acción explícita (`uxyngraphar flow --migrate-schema` o `uxyngraphar repair --projects`) y **siempre** actualizando atómicamente la huella en `~/.uxyngraphar/huellas/<repo>-<hash>.json` para evitar falsos positivos de alteración externa.

---

## 7. Escenarios de fallo previsualizados y contramedidas (playbooks)

| ID | Escenario de fallo real | Causa raíz verificada en código | Contramedida cerrada en este plan |
|----|-------------------------|---------------------------------|-----------------------------------|
| **E-01** | **Todo el catálogo de sistemas deja de validar/instalar tras un bump a `2.0.0`.** | Los 28+ sistemas de `MI SISTEMAS` y `.uxyngraphar/` declaran `"motor": ">=1.0,<2"`, y `especificacion.py:87` exige `actual < techo`. | Mantener la versión en **`1.x`** durante todo este plan (§2 #2). |
| **E-02** | **Bypass de seguridad: un agente ejecuta acciones "Solo una persona".** | `.claude/settings.json` en repos existentes solo niega `UXYNGRAPHAR_HUMANO=1`; si se habilita `UXYNGRAPHAR_HUMAN=1` antes, el agente pasa la barrera. | `protecciones.py` deniega ambas variables **primero** (§5.9); no aceptar `UXYNGRAPHAR_HUMAN=1` en `uxyn_base.py` durante protocolo v1. |
| **E-03** | **El build Docker de `uxyngraphar-backend` y el Creador web se rompen en producción.** | `Dockerfile` / `Containerfile` / `kit-cli.protocol.ts` buscan `español/motor/uxyngraphar.py`, llaman CLI ES, leen JSON ES y parsean `pendiente:` en stdout de `pieza`. | PR previo en backend con autodetección `motor/`→`spanish/motor/`→`español/motor/`; congelar `--json` de CLI y `pendiente:` en `1.x` (§3). |
| **E-04** | **`autoactualizar` (1.8.x → 1.9.x) o rollback (`usar 1.8.3`) falla y deja al usuario sin poder actualizar o volver atrás.** | `herramienta.py` de `1.8.x` descarga `instalar-uxyngraphar.py` con `--consola`/`--sin-path`/`--reparar`; `activar_version()` llama `_casa migrar` y `_autocomprobar`; `comprobar_contenido()` exige `motor/cli.py`, `motor/distribucion/arranque.py`, `ARCHIVOS.sha256`. | Mantener asset `instalar-uxyngraphar.py`, flags ES, shims `motor/cli.py` y `motor/distribucion/arranque.py`, `ARCHIVOS.sha256`, y alias `_casa migrar` / `_autocomprobar` en toda `1.x`; probar upgrade + rollback en `test_instalador.py` (§5.4). |
| **E-05** | **El instalador de una línea (`curl ... \| python3 -`) crashea al intentar cargar `locales/*.json` o en Python 3.6 / PowerShell 5.1.** | El instalador corre standalone antes de bajar el zip; `publicar.py` valida `ast.parse(..., feature_version=(3, 6))` y `a_ascii()`. | Embeber `INSTALLER_STRINGS` ES/EN compilado en build por `publicar.py`, 100 % ASCII y Python 3.6, sin lecturas de disco (§5.3). |
| **E-06** | **Workflows de GitHub Actions y hooks `pre-commit` de repos de usuarios fallan masivamente.** | `integracion.py` genera workflows apuntando a `releases/latest/download/instalar-uxyngraphar.py` con `UXYNGRAPHAR_CONSOLA/SIN_ACCESOS/SIN_PATH=1` y `verificar --repo . --formato json --trabajos 4`. | Compatibilidad permanente en `1.x` de esos flags, envs, asset de release y marca `uxyngraphar-integracion` (§2 #5). |
| **E-07** | **Subir un zip > 1 MB en `/api/catalog/import` falla con `413 Payload Too Large`, o el panel no se apaga tras desinstalar.** | `panel.py:222` chequea `"/api/catalogo/importar"` en `do_POST()` **antes** de `_api()`; `panel.py:172` chequea `"/api/herramienta/desinstalar"` y `alcance`/`simular`. | Normalizar la ruta con `normalize_api_path()` ya en `do_POST()` y al inicio de `_api()`, y aceptar ambos sets de claves en el hook de cierre (§6.6). |
| **E-08** | **Las pantallas de sesión caducada / sin sesión / desconectado del panel salen sin textos o en blanco.** | `estatico()` no sirve fuera de `motor/web/`, y si `/api/i18n` requiere cookie de sesión no se puede cargar antes de `/api/redeem` ni tras `403`. | `GET /api/i18n` accesible sin cookie (solo `Host` local válido) + `fallback.js` embebido para estado offline `#desconectado` (§5.3). |
| **E-09** | **Al actualizar con un panel `1.8.x` abierto, se abre un segundo panel huérfano o se pierde la sesión.** | `panel_abierto()` y `url_con_codigo()` llaman `/api/session` y `/api/code` contra el proceso `1.8.x` que solo conoce `/api/sesion` y `/api/codigo`; cambiar `COOKIE` invalida pestañas. | Fallback automático EN → ES en `panel_abierto()`/`url_con_codigo()`, conservar `COOKIE = "uxyn_sesion"` y lectura dual `port`/`puerto` en `panel.json` (§5.4). |
| **E-10** | **Duplicación de tools MCP (42 tools) degrada al agente o rompe clientes estrictos.** | Exponer 21 EN + 21 ES en `tools/list` duplica tokens y causa ambigüedad; ocultar ES sin actualizar `AGENTS.md`/skills rompe instrucciones viejas. | `tools/list` expone solo 21 EN; `tools/call` acepta EN + ES; `UXYNGRAPHAR_MCP_LEGACY_TOOLS=1` opt-in; actualizar `generar.py` y skills en el mismo PR (§6.4). |
| **E-11** | **Renombrar `AgenteError` o módulos partidos rompe en silencio en runtime.** | `rutas_panel_ayudas.py:77` compara `type(e).__name__ == "AgenteError"` por string; `modules/**` tiene `F821` ignorado en `ruff` y usa `globals().update`; `uxyngraphar.py` lista `MODULOS` a mano. | Eliminar checks de nombre de clase por string, usar `path_motor.enlazar()` en todo shim, actualizar `MODULOS` y correr `_autocomprobar` en cada PR (§5.6). |
| **E-12** | **Tests fallan masivamente por `LANG` del runner o `cobertura.py` baja de 69 % o `calidad-de-codigo` rechaza archivos > 350 líneas.** | Runners Ubuntu/Windows tienen `LANG=C.UTF-8`/`en_US.UTF-8`; `cobertura.py` exige `>= 69%`; `calidad-de-codigo` exige `<= 350` líneas; `-W error::ResourceWarning` en CI. | Fijar `UXYNGRAPHAR_LANG=es` en tests legacy + `test_i18n.py` bilingüe; alias en módulos separados `< 350` líneas; `Path.read_text()` sin fugas de FD (§5.7, §5.8). |
| **E-13** | **Equipos mixtos con `flujo.uxyn.json` en Git sufren resets a `manual` o falsas alertas de alteración.** | Reescribir `flujo.uxyn.json` a EN al abrir ensucia Git, desincroniza `huellas/*.json` y rompe a devs en `1.8.x`. | Lectura dual primero sin reescritura automática; migración explícita con actualización atómica de `huellas/*.json` (§6.8). |
| **E-14** | **Fase 5 (`_base/scripts/uxyn/`) rompe todos los sistemas publicados al ejecutar `sincronizar-comun`.** | Los sistemas de `MI SISTEMAS` y del Mercado hacen `import uxyn_base as base`, `python3 $P/scripts/uxyn/verificar.py`, etc. | Fase 5 mantiene wrappers permanentes con nombres/símbolos v1 mientras `FORMATO_MANIFIESTO == 1` (§2 #1). |
| **E-15** | **`completado` (bash/zsh/fish/PowerShell) vuelca 100+ subcomandos duplicados o falla en `argparse` con alias.** | `completado.py` lee `sub.choices` crudo y `argparse` guarda en `args.cmd` el alias ES en lugar del canónico EN. | Normalizar `args.cmd` vía `CLI_COMMAND_ALIASES` y filtrar alias en `completado.py` (§6.3). |

---

## 8. Fases de migración (cerradas con puertas de verificación)

### Fase 0 — Gobernanza, ADR y PRs preventivos

- [x] Plan técnico completo y auditado: `PLAN-CODIGO-EN-E-I18N.md`
- [ ] Crear y aprobar instrucción `INS-YYYYMMDD-code-en-i18n` bajo `.uxyngraphar/trabajo/instrucciones-aprobadas/`
- [ ] Redactar `ADR-0017-code-english-i18n.md` en `spanish/motor/docs/` fijando fronteras v1.x (§2), versionado `1.x`, política MCP y default de idioma
- [ ] Entrada CHANGELOG `planned` / enlace a `ADR-0017`
- [ ] **PR preventivo en `uxyngraphar-backend`:** autodetectar `motor/` → `spanish/motor/` → `español/motor/` en `Dockerfile`, `Containerfile`, `.env.example` y `kit-cli.protocol.ts`
- [ ] **PR preventivo de seguridad en `uxyngraphar-kit`:** actualizar `protecciones.py` para emitir `deny` sobre `UXYNGRAPHAR_HUMANO` **y** `UXYNGRAPHAR_HUMAN` (§5.9)

### Fase 1 — Infraestructura i18n (sin renames masivos)

- [ ] Crear `locales/es/{cli,panel,errors,argparse,installer}.json` y `locales/en/{cli,panel,errors,argparse,installer}.json` con paridad exacta de claves (stub/traducciones iniciales en `en`)
- [ ] Implementar `motor/i18n/` (`t`, `tn`, `get_lang`, `set_lang`, carga desde `KIT_ROOT / "locales"`, modo estricto CI, reemplazo de `ERRNO_ES`/`JSON_ES` y `traducir_argparse()` sensible a `lang`)
- [ ] Exponer `GET /api/i18n` (público en `127.0.0.1`) y `POST /api/settings/lang` (persiste `"lang"` en `casa.json`)
- [ ] Crear `web/js/i18n/` (`initI18n`, `t`, `fallback.js` offline, `<html lang>`, `data-i18n*`) + selector de idioma en el panel
- [ ] Extraer copy de `index.html`, `ui.js`, `app.js`, `api.js` y vistas prioritarias (`inicio`, `proyectos`, `mis-sistemas`, `cuenta`)
- [ ] Añadir `test_i18n.py` (paridad de claves, paridad de placeholders, escaneo de claves usadas, `es` + `en`, cero `ResourceWarning`) y fijar `UXYNGRAPHAR_LANG=es` en el runner de tests legacy
- [ ] **Puerta Fase 1:** `unittest` (Ubuntu + Windows, `-W error::ResourceWarning`), `ruff`, `mypy`, `cobertura >= 69%`, `uxyngraphar verificar` en verde.

### Fase 2 — Renombrar código interno a inglés (sin romper contratos públicos)

- [ ] Eliminar checks frágiles por string de nombre de clase (`type(e).__name__ == "AgenteError"`) y auditar módulos con `globals().update`
- [ ] Renombrar `modules/{catalogo,distribucion,equipo}` → `modules/{catalog,distribution,device}` y `fachadas` → `facades` en PRs acotados por área (un módulo por PR)
- [ ] Renombrar módulos internos y shims planos usando **`path_motor.enlazar()`** para todo shim de compatibilidad ES; actualizar `MODULOS` en `uxyngraphar.py` y `mypy` en `pruebas.yml`
- [ ] Renombrar archivos JS (`vistas/` → `views/`), funciones y variables JS a EN; migrar claves `localStorage` con lectura dual; CSS en oleadas (clases nuevas EN, retiro gradual)
- [ ] Corregir `NOMENCLATURA.md` (`ñ`/`espa%C3%B1ol`) y `pyproject.toml` (`mypy_path` `_base/scripts/uxyn`)
- [ ] **Puerta Fase 2:** `_autocomprobar` pasa, `unittest` + `ruff` + `mypy` + `cobertura >= 69%` + `idiomas.py` en verde.

### Fase 3 — Contratos públicos EN + alias ES (en `1.x`)

- [ ] **Variables de entorno:** implementar `env_aliases.py` para las 26 `UXYNGRAPHAR_*` (respetando §5.9 para `UXYNGRAPHAR_HUMAN`)
- [ ] **Panel HTTP + cliente JS:**
  - Crear `api_aliases.py` (< 350 líneas) y aplicar `normalize_api_path()` en `do_POST()` (antes de `MAX_CUERPO_IMPORTAR`) y al inicio de `_api()` (antes de `/api/redeem`, `propias`, `AUDITADAS`, shutdown de `/api/tool/uninstall`)
  - Migrar los 27 códigos de error y acciones (§6.5) + envelope `{code, message, action}` de forma atómica servidor + `api.js`
  - Implementar fallback EN → ES en `panel_abierto()` y `url_con_codigo()`; soportar `#c=...&welcome=1` y `&bienvenida=1`; conservar `COOKIE = "uxyn_sesion"`
  - Migrar rutas hash en router JS con alias ES → EN y completar extracción de copy restante a `locales/*`
- [ ] **CLI:**
  - Crear `cli_aliases.py` (< 350 líneas), normalizador de `args.cmd` y normalizador `type=` para `choices=` bilingües
  - Añadir `--json` a `piece`/`pieza` (manteniendo `pendiente:` en salida de texto para `uxyngraphar-backend`)
  - Actualizar `completado.py` (`completion`) filtrando alias ES y actualizando `CON_IDS`
  - Tests parametrizados de comandos y flags EN y ES + `verificar --formato json`
- [ ] **MCP:**
  - Crear `mcp_aliases.py` (< 350 líneas); exponer 21 tools + 2 prompts EN en `tools/list` / `prompts/list`, aceptar EN + ES en `tools/call` / `prompts/get` (incluyendo `confirmed_by_human`/`confirmation_phrase` y frases de confirmación EN/ES) + `UXYNGRAPHAR_MCP_LEGACY_TOOLS=1` opt-in
  - Actualizar en el **mismo PR** `generar.py` (`BLOQUE`), `mcp_guide` y `motor/skills/*`
- [ ] **`flujo.uxyn.json` (Paso A):** activar lectura dual ES + EN en `flujo.uxyn.json` y presets (sin reescribir al abrir)
- [ ] **Instalador standalone:** compilar `INSTALLER_STRINGS` ES/EN desde `locales/*/installer.json` en `publicar.py` (Python 3.6 + ASCII) y añadir flags EN manteniendo todos los flags ES
- [ ] **Puerta Fase 3:** matriz completa de tests de alias (CLI, API, MCP, env, instalador, handoff panel) + `test_instalador.py` + pruebas de integración con `uxyngraphar-backend` (`kit-cli.protocol.spec.ts`) en verde.

### Fase 4 — Layout final fuera de `spanish/` y locale `en` completo

- [ ] Mover `spanish/motor/` → `motor/`, `spanish/sistemas-de-gobernanza/_base/` → `governance-systems/_base/`, docs de producto ES → `locales/es/docs/` y traducir `locales/en/docs/`
- [ ] Renombrar `motor/pruebas/` → `motor/tests/` y `motor/web/fuentes/` → `motor/web/fonts/`
- [ ] Actualizar en el **mismo PR**:
  - `.github/workflows/pruebas.yml` y `publicar.yml` (quitar `working-directory: spanish`, actualizar rutas de `dist/`, `CHANGELOG.md`, `cobertura`, `mypy`, `ruff`)
  - `pyproject.toml` (`extend-exclude`, `per-file-ignores`, `mypy_path`, `coverage.omit`)
  - `publicar.py` (`KIT_ROOT`, `LOCALES_ROOT`, zip con `motor/` + `governance-systems/_base/` + `locales/` + `ARCHIVOS.sha256` + shims v1.x `motor/cli.py` y `motor/distribucion/arranque.py`)
  - Scripts de desarrollo (`panel`, `stop`/`parar`, `test`/`probar`)
  - Ajustes locales de gobernanza (`.uxyngraphar/trabajo/{idiomas-del-codigo,calidad-de-codigo,documentacion-espejo}/ajustes.uxyn.json` y `ARQUITECTURA.md`)
  - `AGENTS.md`, `AGENTES.md`, `CLAUDE.md`, `README.md` raíz y `motor/skills/*/SKILL.md`
- [ ] **PRs coordinados en repos hermanos:** actualizar `uxyngraphar-landing` (`sync-catalog.mjs`, `catalog.test.ts`, `navigation.content.ts`) y `uxyngraphar-frontend` (`content/documentacion/`)
- [ ] Completar al 100 % las traducciones en `locales/en/*.json` (cero `TODO`)
- [ ] Validar prueba de escalabilidad: añadir un locale sintético `locales/fr` en test temporal sin tocar el motor
- [ ] Probar en release candidate el **camino real de upgrade `1.8.3` → `1.9.x` y rollback `1.9.x` → `1.8.3`** (tanto en Ubuntu como en Windows)
- [ ] **Puerta Fase 4:** release candidate verificada de punta a punta (instalación limpia, upgrade desde `1.8.3`, rollback a `1.8.3`, `kit-cli.protocol.spec.ts` del backend en verde, CI de usuario simulado con workflow `1.7.0` en verde).

### Fase 5 — Refactor interno de `_base` (compatible con Protocolo v1)

- [ ] Refactorizar la lógica interna de `governance-systems/_base/scripts/uxyn/` a inglés ASCII **manteniendo shims permanentes de archivo y API Python v1** (`uxyn_base.py`, `uxyn_fichas.py`, `uxyn_mejoras.py`, `uxyn_memorias.py`, `uxyn_permisos.py`, `verificar.py`, `verificar-integridad.py`, `verificar-fichas.py`, `fichas.py`, `memorias.py`, `mejoras.py`, `andamiar.py`)
- [ ] Verificar que todos los sistemas de `MI SISTEMAS` y `.uxyngraphar/` pasan sus pruebas y `verificar.py` tras `sync-shared`
- [ ] Plantillas de contenido en `_base`: parametrizar por campo `"idioma"` del sistema (`es` / `en`) sin alterar claves del manifiesto v1
- [ ] **Fuera de esta fase (ADR futuro de Protocolo v2):** renombrar nombres de archivo `*.uxyn.*`, claves de `sistema.uxyn.json`, `motor >= 2.0`, retiro definitivo de alias ES y migración de ids publicados en el Mercado.

---

## 9. Orden de PRs recomendado (ejecución sin regresiones)

1. **PR 0a (`uxyngraphar-backend`):** autodetección de ruta del kit en `Dockerfile`, `Containerfile` y `kit-cli.protocol.ts`.
2. **PR 0b (`uxyngraphar-kit`):** `ADR-0017` + instrucción `INS-*` + `protecciones.py` denegando ambas variables `UXYNGRAPHAR_HUMANO` y `UXYNGRAPHAR_HUMAN`.
3. **PR 1:** Infraestructura `i18n/` + `GET /api/i18n` + `js/i18n/` + selector de idioma + extracción chrome panel/CLI + `test_i18n.py`.
4. **PR 2a–2c:** Renames internos Python por área (`catalog` → `repo` → `device` → `distribution` → `panel`/`cli`) con shims `path_motor.enlazar()`, `MODULOS` y `mypy` actualizados en cada PR.
5. **PR 3:** Panel JS identifiers (`views/`, funciones EN, lectura dual `localStorage`) + completar `t()` en todas las vistas.
6. **PR 4:** `api_aliases.py` + normalización en `do_POST()`/`_api()` + 27 códigos de error EN + handoff dual `panel_abierto()` + cliente `api.js` EN + rutas hash EN.
7. **PR 5:** `env_aliases.py` + `cli_aliases.py` + `mcp_aliases.py` + `completado.py` + `generar.py`/skills + lectura dual `flujo.uxyn.json` + instalador bilingüe 3.6.
8. **PR 6:** Relocate fuera de `spanish/` (`motor/`, `governance-systems/_base/`, `locales/`, `tests/`, `fonts/`, CI, `pyproject.toml`, `publicar.py`, ajustes `.uxyngraphar/`).
9. **PR 7:** Completar 100 % `locales/en` + PRs de sync en `uxyngraphar-landing` y docs de `uxyngraphar-frontend`.
10. **PR 8:** Refactor interno de `_base/scripts/uxyn/` con shims v1 + verificación contra todos los sistemas de `MI SISTEMAS`.

**Regla estricta por PR:** un área acotada; `unittest -W error::ResourceWarning` + `ruff` + `mypy` + `cobertura >= 69%` + `_autocomprobar` + `uxyngraphar verificar` en verde; **nunca** mezclar rename de contratos públicos con relocate de árbol (`spanish/` → raíz) en el mismo PR.

---

## 10. Criterios de hecho (Definition of Done)

- [ ] Todos los identificadores y archivos bajo `motor/` en inglés ASCII (`idiomas.py` en verde sin excepciones pendientes)
- [ ] Cero copy de UI / CLI help / `ERRNO` / `JSONDecodeError` hardcodeada en lógica (salvo `fallback.js` offline e `INSTALLER_STRINGS` generado en build)
- [ ] `locales/es` y `locales/en` con 100 % de paridad de claves y placeholders, verificada en CI (`test_i18n.py`)
- [ ] Contratos canónicos EN en CLI, API del panel, MCP, variables de entorno y router hash, con cobertura de tests para **EN y ES**
- [ ] Prueba de escalabilidad verificada: añadir `locales/fr` no requiere modificar código del motor
- [ ] Upgrade real `1.8.3` → `1.9.x`, rollback `1.9.x` → `1.8.3` y handoff con panel abierto pasan en Linux y Windows
- [ ] `uxyngraphar-backend` (`kit-cli.protocol.spec.ts` y build Docker), `uxyngraphar-landing` (`sync-catalog` y tests) y workflow CI de usuario tipo `1.7.0` pasan contra el kit nuevo
- [ ] Protecciones `.claude/settings.json` bloquean `UXYNGRAPHAR_HUMANO` y `UXYNGRAPHAR_HUMAN` sin brechas de escalada
- [ ] `motor/VERSION` sigue en `1.x` y los 28+ sistemas de `MI SISTEMAS` y `.uxyngraphar/` validan e instalan sin cambios
- [ ] No quedan rutas `spanish/motor` como canónicas en CI, docs de agente ni scripts del repo

---

## 11. Fuera de alcance (explícito — futuros ADRs)

- Refactor general de `uxyngraphar-frontend`, `uxyngraphar-backend` o `uxyngraphar-landing` (más allá de los PRs mínimos de compatibilidad listados en §3)
- **Protocolo de sistemas v2** (renombrar `sistema.uxyn.json` / claves del manifiesto / carpetas `.uxyngraphar/sistemas-de-gobernanza/`)
- **Bump a `motor` `2.0.0`** y retiro definitivo de alias ES (requiere ADR de Protocolo v2 + migración de `"motor": ">=1.0,<2"` en todo el Mercado)
- Migración de claves HTTP de red de `remoto.py` ↔ `uxyngraphar-backend` (`/v1/dispositivo/*`, `/v1/sistemas/*`)
- Renombre masivo de ids de sistemas ya publicados en el Mercado
- Duplicar el motor por idioma

---

## 12. Referencias internas auditadas

- Política de idioma de código: `.uxyngraphar/sistemas-de-gobernanza/idiomas-del-codigo/scripts/idiomas.py` y `.uxyngraphar/trabajo/idiomas-del-codigo/ajustes.uxyn.json`
- Calidad y cobertura: `.uxyngraphar/trabajo/calidad-de-codigo/ajustes.uxyn.json` (`limite_lineas: 350`), `spanish/motor/pruebas/cobertura.py` (`SUELO = 69`), `pyproject.toml`
- Rename previo de locale path: CHANGELOG motor `1.8.2` (`español/` → `spanish/`); versión actual `1.8.3`
- Adopción EN deferida i18n UI: `INS-20261202-adopcion-kit-en`
- CLI y completado: `spanish/motor/modules/cli/application/{cli_analizador.py,cli.py,uxyngraphar.py}`, `spanish/motor/modules/catalogo/application/completado.py`
- Panel y rutas: `spanish/motor/modules/panel/application/{panel.py,panel_Servidor.py,rutas_panel_ayudas.py,rutas_panel_tablas.py}`, `spanish/motor/web/{index.html,js/api.js}`
- MCP y conexiones: `spanish/motor/modules/equipo/application/{mcp_servidor.py,herramientas_mcp_nucleo.py,herramientas_mcp_escritura.py,conexiones.py,remoto*.py,agente.py}`
- Distribución, casa e instalador: `spanish/motor/distribucion/{arranque*.py,publicar.py}`, `spanish/motor/modules/equipo/application/{casa.py,herramienta.py}`
- Protecciones, protocolo e integración: `spanish/motor/modules/repo/application/{protecciones.py,integracion.py}`, `spanish/motor/modules/catalogo/application/{especificacion.py,generar.py}`, `spanish/sistemas-de-gobernanza/_base/scripts/uxyn/uxyn_base.py`
- Acoplamiento monorepo: `uxyngraphar-backend/{Dockerfile,Containerfile,src/modules/creator/infrastructure/kit-cli.protocol.ts,src/modules/devices/presentation/devices-public.controller.ts}`, `uxyngraphar-landing/{scripts/sync-catalog.mjs,src/site.config.ts}`
