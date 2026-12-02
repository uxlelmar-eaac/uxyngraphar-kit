# uxyngraphar — kit (español)

Catálogo de **sistemas de gobernanza** para repos trabajados por personas y agentes de IA, y la herramienta que los instala.
Cada sistema es un **entorno de trabajo completo** para un conjunto acotado de problemas: qué resuelve y qué no, sus límites,
su proceso por fases, sus skills, sus herramientas, su andamiaje y sus ejemplos, todo dentro de su carpeta.

```
español/                  (mapa completo: ../readme.uxyn.md)
  motor/                  herramienta: instala, actualiza, panel, catálogo…
    uxyngraphar.py        comando único (panel, instalar, flujo, andamiar…)
    VERSION · CHANGELOG.md · readme.uxyn.md · ARQUITECTURA.md
    docs/                 ESPECIFICACION · NOMENCLATURA · guías · GENERADOR
    fachadas/<área>/       fachadas públicas (import cli, catalogo, panel, …)
    modules/              código por área (application / shared / integrations)
    common/config/        nomenclatura.json · vocabulario.json
    web/                  interfaz del panel (HTML, CSS, JS)
    distribucion/         fachadas del instalador de una línea
    pruebas/ · skills/
  sistemas-de-gobernanza/ catálogo fuente (_base = protocolo; el resto se publica al servidor)
```

## De dónde salen los sistemas

El instalador llega vacío. Los sistemas viven en el servidor (`/v1/sistemas`, ADR 0007) y se traen al equipo:

```
uxyngraphar buscar secretos          # busca en el servidor (sin red, en el último índice guardado)
uxyngraphar info secretos-y-credenciales
uxyngraphar instalar secretos-y-credenciales --repo .   # lo trae si hace falta y lo instala
uxyngraphar cache                    # lo traído: ~/.uxyngraphar/sistemas-de-gobernanza/<editor>/<id>/<version>/
uxyngraphar sincronizar              # con sesión: trae tu biblioteca (lo obtenido, comprado y tuyo, ADR 0012)
```

Con la sesión iniciada, el kit sincroniza tu biblioteca al iniciar sesión, al abrir el panel y con
`uxyngraphar sincronizar`: descarga a la caché lo adquirido (también lo de pago y lo privado, que no salen en el índice
público), comprueba cada sha256 y nunca toca los repos. Cada repo avisa «Actualización disponible» y se actualiza
cuando lo decides (`uxyngraphar actualizar` o el botón del panel, con respaldo para `deshacer`). Sin sesión o sin red,
todo sigue funcionando con la caché.

Quien escribe sistemas trabaja con un catálogo local (`UXYNGRAPHAR_CATALOGO`, `catalogo_local` en `casa.json` o, si
no, `~/.uxyngraphar/catalogo/` con la herramienta instalada y este `sistemas-de-gobernanza/` en el repositorio; fuera de
`versiones/`, así que reparar, actualizar o cambiar de versión no lo tocan), conecta el equipo una vez con `uxyngraphar iniciar-sesion` (apruebas el código en la
web; `uxyngraphar sesion` dice con qué cuenta y `cerrar-sesion` lo desconecta) y publica con `uxyngraphar publicar <id>`
(o `--todos`, `--simular`). En CI, `UXYNGRAPHAR_TOKEN` con un token de automatización. Si un id está en local y en el servidor, se instala la versión más alta; a igual, la local.
`UXYNGRAPHAR_SIN_RED=1` trabaja solo en local.

## El protocolo de sistemas

`sistemas-de-gobernanza/_base/` rige **la estructura**, no el contenido (contrato completo en [`ESPECIFICACION.md`](docs/ESPECIFICACION.md) §2;
criterio de diseño en [`GUIA-DE-SISTEMAS.md`](docs/GUIA-DE-SISTEMAS.md)):

- **Núcleo obligatorio:** `sistema.uxyn.json` (con `alcance`: problemas que cubre y lo que deriva a otros sistemas), `readme.uxyn.md`
  (bloque de entrada generado + texto libre), `sistema.uxyn.md` (la descripción del sistema), `memorias.uxyn.md` (qué conviene
  recordar del proyecto), `limites.uxyn.md` (reglas duras y cuándo detenerse) y `permisos.uxyn.md` (qué hace el agente solo y qué
  decide una persona, generado desde `permisos` del manifiesto) más `scripts/comun/` (con `memorias.py` y `uxyn_permisos.py`).
- **Memorias del proyecto:** viven en `.uxyngraphar/trabajo/<id>/memorias/`. El agente las lee siempre al activar el
  sistema y solo propone nuevas; la persona las aprueba o archiva (`memorias.py aprobar|archivar --humano` o la pestaña
  «Memorias» del panel). Contrato en [`ESPECIFICACION.md`](docs/ESPECIFICACION.md) §2.3.
- **Límites y permisos:** el agente no ejecuta las acciones de «Solo una persona» ni toca las rutas protegidas o fuera de
  la IA; los scripts propios lo imponen con `uxyn_permisos.exigir`. Contrato en [`ESPECIFICACION.md`](docs/ESPECIFICACION.md) §2.4.
- **Piezas estándar opcionales**, con forma fija y declaradas en `piezas`: `proceso` (`proceso/<fase>.md`),
  `skills` (`skills/<nombre>/SKILL.md`), `componentes`, `herramientas`, `andamiaje`, `plantillas`, `referencia`, `ejemplos`,
  `pruebas` y `cambios` (`CHANGELOG.md`).
- **Extensiones libres**, declaradas en `extensiones` con su propósito: lo que no encaje en una pieza.

Solo es error lo que rompe la estructura (núcleo, piezas declaradas frente a presentes, forma de cada pieza, entradas sin declarar);
lo demás son avisos (más de 5 problemas, problemas sin cubrir, piezas recomendadas para la familia). Agregar, quitar o actualizar
una pieza es un comando; quitar un sistema es borrar su carpeta.

Cada sistema lleva todo lo que necesita para funcionar y verificarse: copiar su carpeta a otro `.uxyngraphar/sistemas-de-gobernanza/` basta.
Las skills viven solo dentro del sistema (el agente las lee desde ahí; nada se copia a `.cursor/` ni `.claude/`).
Los nombres siguen [`NOMENCLATURA.md`](docs/NOMENCLATURA.md); `validar` y `crear` la comprueban.
El sistema de referencia es `arquitectura-monolitica-por-capas` (en el servidor: `uxyngraphar info arquitectura-monolitica-por-capas`), que usa todas las piezas.

## En un repo

```
mi-repo/
  AGENTES.md                       bloque generado: protocolo de entrada antes de tocar código
  .uxyngraphar/
    INDICE.md                      sistemas instalados, frases de activación y problemas que cubren (generado)
    FLUJO.json                     flujo activo del agente (lo decide una persona)
    flujos/                        presets nombrados del proyecto (opcional)
    sistemas-de-gobernanza/                      sistemas instalados (inmutables)
      arquitectura-monolitica-por-capas/  readme.uxyn.md  sistema.uxyn.md  memorias.uxyn.md  limites.uxyn.md  permisos.uxyn.md  proceso/  skills/  …  integridad.uxyn.json
    trabajo/                       el trabajo del proyecto
      decisiones-de-arquitectura/completadas/ADR-20261105-orm.md
      decisiones-de-arquitectura/memorias/MEM-20261105-orm-sin-migraciones.md
      instrucciones-aprobadas/instrucciones/pendientes/INS-20261105-landing.md
```

El agente **pasa primero** por `INDICE.md` y `FLUJO.json` (y los presets de `flujos/` si hay). Prioridad: sistemas
nombrados en el pedido («usa el sistema X» / «sigue el protocolo X»); si no, el modo del flujo activo; en `manual` (u
ambigüedad) pregunta. Entonces sigue el bloque de entrada del README del sistema: integridad, `sistema.uxyn.md` (si el pedido
está fuera de alcance, deriva), las memorias (`memorias.uxyn.md` y las vigentes del proyecto), `limites.uxyn.md` y `permisos.uxyn.md`, las fases de `proceso/` en orden y las skills que cada fase cita.

## El panel

`uxyngraphar` (o su acceso directo) abre el panel en el navegador. Áreas (ADR 0015):

- **Inicio**: sistemas en curso y el siguiente paso del ciclo; avisos de proyectos y atajos.
- **Taller**: el objeto es el sistema de gobernanza. Lista unificada (borradores web + locales) con
  insignias web / equipo / instalado. Al abrir uno: franja Origen, carril de ciclo
  (Borrador → En equipo → En proyecto → Mercado), barra de salida (Descargar .zip, Traer/Guardar,
  Instalar, Publicar), archivos/editor por defecto y uxyn en columna estrecha. «Por revisar» queda
  fijo encima del editor. **Guardar en la web** no es lo mismo que **Publicar en el Mercado**.
- **Mis sistemas**: los sistemas de tu catálogo local en carpetas (anidadas) que ordenas arrastrando
  o con «Mover a…». Las carpetas solo ordenan la vista (`.organizacion.json` en la carpeta del
  catálogo; no mueven nada en el disco). Por sistema: abrir en el Taller, instalar, descargar .zip,
  duplicar, cambiar el nombre y eliminar a la **papelera** (con «Deshacer»; la vista Papelera
  restaura o borra para siempre). Nada de esto toca el servidor. Rutas: `/api/mis-sistemas`
  (GET: vista, `papelera`, `avisos`; POST: `carpeta`, `mover`, `eliminar`, `restaurar`, `vaciar`,
  `duplicar`, `renombrar`).
- **Proyectos**: añade carpetas con el explorador. En cada proyecto: instalar, actualizar, reparar o
  quitar sistemas; memorias; flujo del asistente (activo + **presets** en `.uxyngraphar/flujos/`); revisión.
  Los **flujos guardados** de la casa (reutilizables entre proyectos) se abren desde aquí.
- **Mercado**: busca sistemas publicados en el servidor, tráelos e instálalos.
- **Cuenta**: herramienta y sesión, conexiones (agentes IDE y respaldo en GitHub de tus sistemas y flujos), borradores web y logs del panel.
- **Proyecto**: interruptor «Subir uxyngraphar a git» (bloque marcado en `.gitignore`; `uxyngraphar git`).

Solo escucha en `127.0.0.1`. La URL que se abre lleva un código de un solo uso (vale 60 s) que la pestaña canjea por una
cookie `HttpOnly`; rechaza otro `Host` u `Origin` y envía CSP en todas las respuestas. Hay un panel por equipo: abrirlo otra vez reabre el mismo. Corre en su
propio proceso, así que puedes cerrar la terminal desde la que lo abriste. Se cierra con «Cerrar el panel», con
`uxyngraphar panel --cerrar` o solo cuando no queda ninguna pestaña abierta (`panel --mantener` lo evita), y libera el puerto.
`panel --primer-plano` lo deja atado a la terminal (Ctrl+C lo cierra); si no arranca, el motivo queda en `panel.log` de la
carpeta de uxyngraphar.

El instalador pregunta si quieres accesos directos (menú o Inicio, escritorio, barra de tareas o dock); también se cambian
desde el panel o con `uxyngraphar accesos menu,escritorio,barra`.

### Errores de la API

Todo error responde `{"error": {"codigo", "mensaje", "accion"}}`; `accion` dice qué puede ofrecer la web.

| Código | Estado | Acción | Cuándo |
|---|---|---|---|
| `campo_obligatorio` | 400 | — | falta un campo del pedido |
| `proyecto_no_registrado` | 400 | `registrar` | se quiere cambiar una carpeta que no está en «Mis proyectos» |
| `falta_confirmacion` | 400 | `confirmar` | acción que borra o mueve trabajo sin `confirmar` |
| `ajustes_claude_invalidos` | 400 | `corregir_ajustes` | `.claude/settings.json` no es JSON válido |
| `sin_sesion_cuenta` | 401 | `iniciar_sesion` | hace falta la sesión con tu cuenta (Cuenta › Conectar) |
| `uxyn_sin_ia` | 400 | `configurar_ia` | uxyn no tiene ninguna IA: ni clave en la cuenta (Cuenta → IA y conexiones) ni IA de la plataforma |
| `uxyn_limite`, `uxyn_proveedor`, `uxyn_solicitud`, `uxyn_interno` | 400 | `reintentar` | el turno de uxyn falló (límite de uso, proveedor de IA, petición o error interno; contrato uxyn 2) |
| `de_pago` | 402 | `comprar` | el sistema es de pago y tu cuenta no lo tiene: cómpralo en el Mercado |
| `sin_permiso` | 403 | — | el sistema de archivos no deja leer o escribir |
| `no_encontrado` | 404 | — | no existe lo pedido (proyecto, sistema, archivo…) |
| `ya_existe` | 400 | — | ya existe lo que se quería crear |
| `pedido_invalido` | 400 | — | otro dato del pedido no vale |
| `json_invalido` · `content_length_invalido` | 400 | — | el cuerpo del pedido está mal formado |
| `sin_sesion` · `codigo_caducado` | 403 | `abrir_de_nuevo` | pestaña sin cookie válida, o enlace ya usado o caducado |
| `host_no_permitido` · `origen_no_permitido` | 403 | — | `Host` u `Origin` que no son del panel |
| `ruta_desconocida` | 404 | — | la ruta de la API no existe |
| `metodo_no_permitido` | 405 | — | otro método que GET o POST (cabecera `Allow`) |
| `proyecto_ocupado` | 409 | `reintentar` | otro proceso está cambiando el proyecto |
| `pedido_demasiado_grande` | 413 | — | cuerpo de más de 1 MiB |
| `error_interno` | 500 | `ver_registro` | fallo no previsto; `detalle` y `registro` dicen dónde mirar |

## Uso

Desde `español/` (instalado, basta `uxyngraphar …`):

```bash
python3 motor/uxyngraphar.py                         # panel en el navegador
python3 motor/uxyngraphar.py catalogo                # sistemas disponibles (con avisos)
python3 motor/uxyngraphar.py validar --completitud   # piezas de cada sistema y recomendadas que faltan
python3 motor/uxyngraphar.py instalar secretos-y-credenciales instrucciones-aprobadas --repo ../mi-app --base instrucciones-aprobadas
python3 motor/uxyngraphar.py andamiar arquitectura-monolitica-por-capas modulo-servidor --nombre orders --repo ../mi-app   # simula; --aplicar crea
python3 motor/uxyngraphar.py flujo --repo ../mi-app --modo leer_por_defecto --leer secretos-y-credenciales
python3 motor/uxyngraphar.py flujo guardar-como "Desarrollo" --repo ../mi-app   # preset del proyecto
python3 motor/uxyngraphar.py flujo activar desarrollo --repo ../mi-app         # escribe FLUJO.json activo
python3 motor/uxyngraphar.py proyectos agregar ../mi-app ../otra-app   # proyectos que gestiona el panel
python3 motor/uxyngraphar.py flujos-guardados guardar "API con revisión" --repo ../mi-app
python3 motor/uxyngraphar.py flujos-guardados aplicar api-con-revision ../otra-app
python3 motor/uxyngraphar.py retirar --repo ../mi-app # quita uxyngraphar del proyecto (conserva el trabajo)
python3 motor/uxyngraphar.py deshacer --repo ../mi-app            # vuelve a antes del último cambio (--lista: los posibles)
python3 motor/uxyngraphar.py nomenclatura migrar --repo ../mi-app # fichas al vocabulario nuevo (simula; --aplicar)
python3 motor/uxyngraphar.py verificar --repo ../mi-app --formato json --trabajos 4
python3 motor/uxyngraphar.py grupos guardar sistema ../api ../web # y: grupos actualizar|verificar|matriz sistema
python3 motor/uxyngraphar.py diagnostico --anonimizar            # informe para entender qué pasa o pegarlo en una incidencia
python3 motor/uxyngraphar.py completado bash >> ~/.bashrc        # autocompletado (también zsh, fish y powershell)
python3 -m unittest discover -s motor/pruebas -t motor/pruebas
```

Crear o cambiar un sistema (o desde la pestaña Catálogo del panel). El generador ([`GENERADOR.md`](docs/GENERADOR.md)) crea un
sistema completo desde una especificación JSON o guía su creación paso a paso; los agentes de IA siguen
[`GUIA-PARA-AGENTES.md`](docs/GUIA-PARA-AGENTES.md):

```bash
python3 motor/uxyngraphar.py generar plantilla --id contratos-de-pago > spec.json   # especificación de partida
python3 motor/uxyngraphar.py generar desde spec.json --aplicar          # sistema completo (sin --aplicar, simula)
python3 motor/uxyngraphar.py generar pendientes contratos-de-pago       # qué falta y la siguiente acción (--json)
python3 motor/uxyngraphar.py crear contratos-de-pago --titulo "Contratos de pago" --familia arquitectura --piezas proceso,skills,cambios
python3 motor/uxyngraphar.py pieza contratos-de-pago agregar ejemplos   # o: quitar <pieza>
python3 motor/uxyngraphar.py indice-sistema contratos-de-pago           # tras editar sistema.uxyn.json a mano
python3 motor/uxyngraphar.py version contratos-de-pago menor
python3 motor/uxyngraphar.py actualizar --repo ../mi-app
```

Un sistema creado con `crear` no valida hasta rellenar los marcadores `{{…}}` de su núcleo (`sistema.uxyn.md` y `alcance`);
`generar pendientes` dice dónde están.
