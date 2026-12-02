# Calidad de skills en uxyngraphar

Las skills del producto viven **dentro de un sistema de gobernanza** (`skills/<nombre>/SKILL.md`), ligadas a `resuelve` y al `proceso/`. No son un catálogo global instalable en `~/.agents` ni un CLI aparte.

Este documento destila el craft de calidad del taller **uxskillsar** (mismo titular) absorbido en el kit bajo **CC BY 4.0**. La forma normativa sigue en [`ESPECIFICACION.md`](ESPECIFICACION.md); la nomenclatura, en [`NOMENCLATURA.md`](NOMENCLATURA.md) §6.

## Qué se adoptó

| Idea del taller | Cómo queda en el kit |
| --- | --- |
| Contrato de intención (qué promete la `description`) | `description` obligatoria; cuerpo alineado con «Cuándo usarla» |
| Anti-señales | Sección recomendada «Cuándo no usarla» |
| Entradas / validación observable / resultado | Secciones recomendadas «Entradas», «Validación», «Resultado» |
| Una capacidad acotada | Una skill = una acción; el alcance lo pone el sistema |
| Heurísticas de riesgo (`curl\|sh`, secretos literales) | Avisos en `uxyngraphar validar` (pieza `skills`) |
| Auditoría de autoría | Skill [`auditar-skill`](../skills/auditar-skill/SKILL.md) |
| Plantilla rica al crear | Semilla `_base/piezas/skills/` + generador |

## Qué queda fuera a propósito

- Instalador a `~/.agents` / `~/.uxskillsar` y enlaces multi-IDE
- CLI `skills`, packs, vistas `catalog/` / `agent/` para instalación plana
- `engines.json` multi-host y preflight de apps ajenas como producto
- Marketplace de skills sueltas (el Mercado de uxyngraphar publica **sistemas**)
- Descubrimiento automático global por `description` fuera del sistema activo

Esas capas competían con el núcleo inmutable, el `flujo.uxyn.json` y la activación por sistema. Si una skill del sistema trae scripts propios, documenta el entorno en `HERRAMIENTAS.md` del sistema, no con un contrato de hosts globales.

## Checklist al escribir una skill

1. `name` = nombre de la carpeta (infinitivo + objeto, kebab-case).
2. `description`: una frase con qué hace y cuándo usarla (≥ ~24 caracteres útiles).
3. `resuelve`: ids de `alcance.problemas` del manifiesto.
4. Obligatorias: «Cuándo usarla», «Pasos» (pasos concretos: comando o archivo).
5. Recomendadas: «Cuándo no usarla», «Entradas», «Validación», «Resultado».
6. Sin marcadores `{{…}}`, sin secretos literales, sin `curl|…|sh` sin pin.
7. Si una fase la cita, el nombre coincide con `skills/<nombre>/`.

## Cómo comprobar

```bash
# desde spanish/
python3 motor/uxyngraphar.py validar <id> --json
```

Errores = rompen el protocolo. Avisos de secciones recomendadas o riesgos = orientan; corrígelos antes de publicar salvo que la persona acepte dejarlos.

Para un recorrido guiado: skill [`auditar-skill`](../skills/auditar-skill/SKILL.md). Para crear el sistema: [`crear-sistema`](../skills/crear-sistema/SKILL.md).

## Licencia

El contenido de este kit (incluidas estas normas y las skills de autoría del motor) se publica bajo **CC BY 4.0**. Ver [`LICENSING.md`](../../../LICENSING.md).
