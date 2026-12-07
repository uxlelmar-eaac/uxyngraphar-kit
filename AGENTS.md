# Agentes en el repositorio del kit uxyngraphar

Este repositorio es el **kit**: motor y catálogo fuente en `uxyngraphar-kit-backend/` (`motor/`, `governance-systems/`, `locales/` y las herramientas de desarrollo) y el panel web en `uxyngraphar-kit-frontend/`; además tiene sistemas de gobernanza **instalados** en `.uxyngraphar/` (`flujo.uxyn.json` en modo `secuencia`). Antes de cambiar el producto:

1. Lee `.uxyngraphar/flujo.uxyn.json` y recorre la secuencia (bloque de abajo).
2. Lee [`uxyngraphar-kit-backend/locales/es/docs/AGENTES.md`](uxyngraphar-kit-backend/locales/es/docs/AGENTES.md): cómo tocar catálogo fuente y motor.
3. Para crear o cambiar un sistema del catálogo, sigue [`uxyngraphar-kit-backend/motor/docs/GUIA-PARA-AGENTES.md`](uxyngraphar-kit-backend/motor/docs/GUIA-PARA-AGENTES.md): siempre con el generador, nunca copiando a mano.
4. Para contribuir al motor, [`CONTRIBUTING.md`](CONTRIBUTING.md).

<!-- uxyngraphar:inicio -->
## uxyngraphar — sistemas de gobernanza

Este proyecto tiene gobernanza en `.uxyngraphar/` (índice: `.uxyngraphar/indice.uxyn.md`). **Antes de editar código del proyecto**, pasa por este protocolo. Rutas relativas a la carpeta de este archivo.

1. **Entrada obligatoria (cada pedido):** lee `.uxyngraphar/indice.uxyn.md`, `.uxyngraphar/flujo.uxyn.json` y, si existe, lista `.uxyngraphar/flujos/` (presets del proyecto). No empieces a desarrollar hasta saber qué sistemas aplican.
2. **Qué aplicar (prioridad):**
   - Si el pedido nombra un sistema o protocolo («usa el sistema de gobernanza <frase>», «usa el sistema <frase>», «sigue el protocolo <frase>»; frases en `indice.uxyn.md`), **activa esos** aunque el flujo diga otra cosa.
   - Si no nombra ninguno, sigue el modo de `flujo.uxyn.json`:
     - `trabajar_con`: ese es el sistema base: aplícalo en **cada** pedido aunque no lo nombre; si el pedido nombra otros, aplícalos también.
     - `secuencia`: recorre esos sistemas en orden.
     - `leer_por_defecto`: lee el `readme.uxyn.md` de esos sistemas en cada pedido; aplica solo los nombrados (y pregunta si el pedido pide trabajo sin nombrar ninguno).
     - `manual`: **no inventes un sistema ni codifiques a ciegas.** Pregunta qué sistema o preset usar (recomienda con base en `indice.uxyn.md` y en `.uxyngraphar/flujos/`); solo continúa sin gobernanza si la persona lo autoriza de forma explícita en ese pedido.
   - Si hay varios presets en `.uxyngraphar/flujos/` y no está claro, o el pedido pide cambiar de flujo: lista, recomienda, pregunta activar / guardar el actual / quitar. **No escribas** `flujo.uxyn.json` ni `.uxyngraphar/flujos/` tú: indica el comando (`uxyngraphar flujo …`) o el panel; lo decide la persona.
3. **Al activar un sistema `<id>`:** ejecuta `python3 .uxyngraphar/sistemas-de-gobernanza/<id>/scripts/uxyn/verificar-integridad.py`; si falla, detente y avisa. Luego lee `.uxyngraphar/sistemas-de-gobernanza/<id>/readme.uxyn.md`: dice en qué orden leer su alcance (`sistema.uxyn.md`), sus memorias (`memorias.uxyn.md` y `scripts/uxyn/memorias.py listar`), sus límites y permisos (`limites.uxyn.md` y `permisos.uxyn.md`), su proceso por fases y sus skills. Si el pedido cae fuera de su alcance, dilo y no lo resuelvas con ese sistema. Ejecuta sus `verificaciones` antes de terminar.
   - **Memorias del proyecto** (`.uxyngraphar/trabajo/<id>/memorias/`): aplica las vigentes; lo que valga la pena recordar, propónlo con `memorias.py nueva` (queda «propuesta»). Nunca las apruebes ni las archives: eso lo hace la persona.
4. **No edites a mano el núcleo de gobernanza:** `.uxyngraphar/sistemas-de-gobernanza/`, `.uxyngraphar/flujo.uxyn.json`, `.uxyngraphar/flujos/` ni `.uxyngraphar/indice.uxyn.md`. Lee gobernanza con el MCP (`read_system`, `flow`, `project_status`…). El trabajo del agente sin confirmación es `.uxyngraphar/trabajo/<id>/` de los sistemas activos; `ajustes.uxyn.json` de `.uxyngraphar/trabajo/<id>/` sí puede escribirlo el agente tras proponer los valores y recibir confirmación explícita de la persona en el chat.
   - **Si un sistema falla o se queda corto, no lo parches:** propuesta con `python3 .uxyngraphar/sistemas-de-gobernanza/<id>/scripts/uxyn/mejoras.py nueva …` (o `PMS-…` en `.uxyngraphar/trabajo/<id>/propuestas-de-mejora/`) y `uxyngraphar report <id> --improvement <PMS-…>`.
5. **Escritura de gobernanza y acciones con confirmación humana.** Tools MCP de escritura (`install_system`, `repair_project`, `change_flow`…) o CLI/panel: la persona debe aprobar la `confirmation_phrase` (o `UXYNGRAPHAR_HUMANO=1`); nunca inventes esa confirmación. Para acciones de trabajo que piden confirmación de la persona (escribir `ajustes.uxyn.json`, aprobar fichas si el sistema lo permite en chat, etc.), propón el cambio, espera su confirmación explícita en lenguaje natural y ejecútalo directamente; solo pídele que lo ejecute en su terminal cuando el script exija terminal interactiva o `UXYNGRAPHAR_HUMANO=1`.
6. **Si dos sistemas activos se contradicen, detente y pregunta.**
<!-- uxyngraphar:fin -->
