# Agentes en el repositorio del kit uxyngraphar

Este repositorio es el **kit**: motor y catálogo fuente en `español/`, y además tiene sistemas de gobernanza **instalados** en `.uxyngraphar/` (`FLUJO.json` en modo `secuencia`). Antes de cambiar el producto:

1. Lee `.uxyngraphar/FLUJO.json` y recorre la secuencia (bloque de abajo).
2. Lee [`español/AGENTES.md`](español/AGENTES.md): cómo tocar catálogo fuente y motor.
3. Para crear o cambiar un sistema del catálogo, sigue [`español/motor/docs/GUIA-PARA-AGENTES.md`](español/motor/docs/GUIA-PARA-AGENTES.md): siempre con el generador, nunca copiando a mano.
4. Para contribuir al motor, [`CONTRIBUTING.md`](CONTRIBUTING.md) y las decisiones de [`decisiones/`](decisiones/README.md).

<!-- uxyngraphar:inicio -->
## uxyngraphar — sistemas de gobernanza

Este proyecto tiene sistemas de gobernanza en `.uxyngraphar/` (índice: `.uxyngraphar/INDICE.md`). La persona decide cómo trabajas en `.uxyngraphar/FLUJO.json`. Rutas relativas a la carpeta de este archivo.

1. **No leas ni apliques ningún sistema** salvo que el pedido diga «usa el sistema de gobernanza <frase>», «usa el sistema <frase>» o «sigue el protocolo <frase>» (frases en `INDICE.md`) o que `FLUJO.json` lo indique. Lee `FLUJO.json` al empezar cada pedido:
   - `manual`: solo sistemas nombrados en el pedido.
   - `leer_por_defecto`: lee el `README.md` de esos sistemas en cada pedido; aplica solo los nombrados.
   - `trabajar_con`: ese es el sistema base: aplícalo en **cada** pedido aunque no lo nombre; si el pedido nombra otros, aplícalos también.
   - `secuencia`: recorre esos sistemas en orden.
2. **Al activar un sistema `<id>`:** ejecuta `python3 .uxyngraphar/sistemas-de-gobernanza/<id>/scripts/comun/verificar-integridad.py`; si falla, detente y avisa. Luego lee `.uxyngraphar/sistemas-de-gobernanza/<id>/README.md`: dice en qué orden leer su alcance (`SISTEMA.md`), sus memorias (`MEMORIAS.md` y `scripts/comun/memorias.py listar`), sus límites y permisos (`LIMITES.md` y `PERMISOS.md`), su proceso por fases y sus skills. Si el pedido cae fuera de su alcance, dilo y no lo resuelvas con ese sistema. Ejecuta sus `verificaciones` antes de terminar.
   - **Memorias del proyecto** (`.uxyngraphar/trabajo/<id>/memorias/`): aplica las vigentes; lo que valga la pena recordar, propónlo con `memorias.py nueva` (queda «propuesta»). Nunca las apruebes ni las archives: eso lo hace la persona.
3. **Escribe solo en `.uxyngraphar/trabajo/<id>/`** de los sistemas activos. Nunca crees, edites ni borres nada en `.uxyngraphar/sistemas-de-gobernanza/`, `.uxyngraphar/FLUJO.json`, `.uxyngraphar/INDICE.md` ni los `ajustes.json` de `.uxyngraphar/trabajo/`: son de la persona y del panel.
   - **Si un sistema falla o se queda corto, no lo edites:** escribe una propuesta de mejora con `python3 .uxyngraphar/sistemas-de-gobernanza/<id>/scripts/comun/mejoras.py nueva …` (o, si ese sistema no trae `mejoras.py`, un `PMS-AAAAMMDD-<slug>.md` en `.uxyngraphar/trabajo/<id>/propuestas-de-mejora/`) y di a la persona que la envíe al autor con `uxyngraphar reportar <id> --mejora <PMS-…>`. Puede llevar un diff de archivos del sistema, nunca código del proyecto.
4. **Lo que decide una persona lo ejecuta una persona.** Nunca ejecutes las acciones de «Solo una persona» del `PERMISOS.md` de cada sistema ni uses `--humano` ni `UXYNGRAPHAR_HUMANO`: deja la ficha lista y di qué comando debe ejecutar la persona.
5. **Si dos sistemas activos se contradicen, detente y pregunta.**
<!-- uxyngraphar:fin -->
