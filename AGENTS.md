# Agentes en el repositorio del kit uxyngraphar

Este repositorio es el **kit**: motor y catálogo fuente en `español/`, y además tiene sistemas de gobernanza **instalados** en `.uxyngraphar/` (`flujo.uxyn.json` en modo `secuencia`). Antes de cambiar el producto:

1. Lee `.uxyngraphar/flujo.uxyn.json` y recorre la secuencia (bloque de abajo).
2. Lee [`español/AGENTES.md`](español/AGENTES.md): cómo tocar catálogo fuente y motor.
3. Para crear o cambiar un sistema del catálogo, sigue [`español/motor/docs/GUIA-PARA-AGENTES.md`](español/motor/docs/GUIA-PARA-AGENTES.md): siempre con el generador, nunca copiando a mano.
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
4. **Escribe solo en `.uxyngraphar/trabajo/<id>/`** de los sistemas activos. Nunca crees, edites ni borres nada en `.uxyngraphar/sistemas-de-gobernanza/`, `.uxyngraphar/flujo.uxyn.json`, `.uxyngraphar/flujos/`, `.uxyngraphar/indice.uxyn.md` ni los `ajustes.uxyn.json` de `.uxyngraphar/trabajo/`: son de la persona y del panel.
   - **Si un sistema falla o se queda corto, no lo edites:** escribe una propuesta de mejora con `python3 .uxyngraphar/sistemas-de-gobernanza/<id>/scripts/uxyn/mejoras.py nueva …` (o, si ese sistema no trae `mejoras.py`, un `PMS-AAAAMMDD-<slug>.md` en `.uxyngraphar/trabajo/<id>/propuestas-de-mejora/`) y di a la persona que la envíe al autor con `uxyngraphar reportar <id> --mejora <PMS-…>`. Puede llevar un diff de archivos del sistema, nunca código del proyecto.
5. **Lo que decide una persona lo ejecuta una persona.** Nunca ejecutes las acciones de «Solo una persona» del `permisos.uxyn.md` de cada sistema ni uses `--humano` ni `UXYNGRAPHAR_HUMANO`: deja la ficha lista y di qué comando debe ejecutar la persona.
6. **Si dos sistemas activos se contradicen, detente y pregunta.**
<!-- uxyngraphar:fin -->
