---
name: auditar-skill
description: Audita las skills de un sistema del catálogo del kit (frontmatter, secciones, resuelve y riesgos evidentes) con uxyngraphar validar y entrega un informe Markdown.
---

# Auditar skill

Skill para quien crea o revisa sistemas en el repositorio del kit. Revisa `skills/<nombre>/SKILL.md` de un sistema frente al protocolo y a [`CALIDAD-DE-SKILLS.md`](../../docs/CALIDAD-DE-SKILLS.md). `$U` es `python3 motor/uxyngraphar.py` desde la raíz del kit.

**Una capacidad:** auditar. **Fuera de alcance:** reescribir el sistema entero, instalarlo en un proyecto o publicar sin que la persona lo pida.

## Cuándo usarla

- La persona pide auditar, revisar o validar las skills de un sistema del catálogo.
- Tras completar skills nuevas o migrar contenido desde otra fuente, antes de `generar pendientes` en «listo».

## Cuándo no usarla

- Crear un sistema desde cero → [`crear-sistema`](../crear-sistema/SKILL.md).
- Auditar el núcleo, el proceso o las fichas sin mirar skills → `validar` / `generar pendientes` del sistema completo.
- Revisar skills globales de un IDE (`~/.agents`, Cursor, Claude) → fuera del producto uxyngraphar.

## Entradas

- Id del sistema en `sistemas-de-gobernanza/<id>/` (o ruta al `SKILL.md` concreto).
- Opcional: nombre de una skill (`skills/<nombre>/`) para acotar el informe.

## Pasos

1. Confirma que estás en el kit (raíz del kit) y que `$U version` responde. Si no → aborta.
2. Localiza el sistema: `$U validar <id> --json`. Si el id no existe, aborta y sugiere listar con `$U validar --json`.
3. Revisa errores y avisos del JSON que mencionen `skills/` (secciones, `resuelve`, marcadores, riesgos).
4. Lectura manual breve de cada `SKILL.md` (o la pedida): `description` dice qué hace y cuándo; `name` = carpeta; `resuelve` cita problemas del alcance; hay «Cuándo usarla» y «Pasos»; conviene «Cuándo no usarla», «Entradas», «Validación», «Resultado»; sin `{{…}}` pendientes ni secretos literales ni `curl|sh`.
5. Entrega el informe según Resultado. No edites el sistema salvo que la persona pida aplicar un cambio concreto y lo confirme.

## Validación

- El informe lista errores/avisos de `validar` sobre skills y al menos tres comprobaciones manuales con ok/fallo.
- Caso mínimo: auditar un sistema con pieza `skills` → veredicto coherente con el JSON de `validar`.
- Si `validar` falla por el núcleo u otras piezas, el informe lo menciona pero el foco sigue siendo `skills/`.

## Resultado

Informe Markdown en el chat (o archivo si la persona lo pide), con:

- Id del sistema y skills revisadas
- Errores y avisos de `validar` relativos a `skills/`
- Hallazgos manuales (ok/fallo)
- Veredicto: `listo` | `mejorar` | `bloquear`

```text
# Auditoría de skills: <id>
validar: N errores / M avisos en skills/
Manual: description OK; resuelve OK; sin marcadores OK
Veredicto: listo
```
