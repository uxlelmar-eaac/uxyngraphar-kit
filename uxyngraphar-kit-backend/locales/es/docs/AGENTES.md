# Agentes en el kit uxyngraphar

Esta carpeta contiene el **motor** (`motor/`) y el **catálogo fuente** (`sistemas-de-gobernanza/`). En la raíz del repositorio también hay sistemas **instalados** en `.uxyngraphar/` con `flujo.uxyn.json` en modo secuencia: antes de cambiar el producto, sigue ese flujo (bloque en [`../AGENTS.md`](../../../../AGENTS.md)).

## Catálogo y motor (fuente)

- **Crear un sistema:** sigue [`motor/docs/GUIA-PARA-AGENTES.md`](../../../motor/docs/GUIA-PARA-AGENTES.md) y usa siempre el generador
  (`python3 motor/uxyngraphar.py generar …` o `crear`); nunca copies `sistemas-de-gobernanza/_base/` ni otro sistema a mano.
- **Cambiar un sistema:** edita solo `sistemas-de-gobernanza/<id>/`; tras tocar `sistema.uxyn.json`, `python3 motor/uxyngraphar.py indice-sistema <id>`.
  Cierra con `python3 motor/uxyngraphar.py generar pendientes <id> --json` en «listo», su `CHANGELOG.md` y su versión.
- **Al empezar:** `python3 motor/uxyngraphar.py sincronizar-comun` (copias locales de `scripts/uxyn/`, que git no versiona).
- **Antes de terminar:** `python3 motor/uxyngraphar.py validar --json` sin errores y, si tocaste el motor,
  `python3 -W error::ResourceWarning -m unittest discover -s motor/tests -t motor/tests` desde `uxyngraphar-kit-backend/`.
- **`sistemas-de-gobernanza/_base/`** es el protocolo del que nacen los sistemas, no un sistema: cambiarlo cambia todos los sistemas nuevos.
- Las normas: [`motor/docs/ESPECIFICACION.md`](../../../motor/docs/ESPECIFICACION.md), [`motor/docs/NOMENCLATURA.md`](../../../motor/docs/NOMENCLATURA.md),
  [`motor/docs/GUIA-DE-SISTEMAS.md`](../../../motor/docs/GUIA-DE-SISTEMAS.md), [`motor/docs/GENERADOR.md`](../../../motor/docs/GENERADOR.md) y
  [`motor/docs/CALIDAD-DE-SKILLS.md`](../../../motor/docs/CALIDAD-DE-SKILLS.md) (skills = pieza del sistema; el taller uxskillsar quedó absorbido aquí).

## Gobernanza instalada en el repo

El trabajo del agente sobre el kit (motor, panel, docs de contribución) lo rige `.uxyngraphar/flujo.uxyn.json`. No edites a mano el núcleo inmutable (`.uxyngraphar/sistemas-de-gobernanza/`, `flujo.uxyn.json`, `flujos/` ni `indice.uxyn.md`). Los `ajustes.uxyn.json` de `.uxyngraphar/trabajo/` puede escribirlos el agente tras proponer los valores y recibir confirmación explícita de la persona en el chat.
