# Proceso núcleo del motor

El kit incluye un **núcleo de proceso** siempre activo (ADR-0018): vinculador de actos + planificador. No son sistemas de gobernanza instalables.

## Vinculador

```bash
uxyngraphar vinculador ruta --acto planificar [--repo .] [--json]
uxyngraphar vinculador mapa [--escribir] [--repo .] [--json]
```

- Clasifica el pedido en un `acto` canónico (`consultar`, `crear`, `planificar`, `continuar-plan`, …).
- Capa 1: destino principal (`motor:planner` o un sistema instalado, con fallback).
- Capa 2: sistemas instalados relevantes por momento (orientar, aclarar, implementar, cerrar…).
- Escribe `.uxyngraphar/proceso/MAPA-DE-VINCULOS.md` con `--escribir`.

## Planificador

```bash
uxyngraphar plan nuevo "Título" [--slug …] [--repo .] [--json]
uxyngraphar plan aprobar PLN-… --humano [--repo .]
uxyngraphar plan siguiente PLN-… [--repo .] [--json]
uxyngraphar plan avanzar|bloquear|derivar-lote|cerrar|indice|estado …
```

- Fichas `PLN-*` en `.uxyngraphar/proceso/planes/<estado>/`.
- `paso_actual` + handoff para continuidad entre sesiones / modelos.
- Aprobar exige `--humano` y plan sin marcadores `{{…}}` (≥2 pasos).

## Separación de roles

| Capacidad | Hace | No hace |
|-----------|------|---------|
| Vinculador | Clasifica, enruta, acota | Planificar ni editar código |
| Planificador | Planes estrictos y continuidad | Autorizar ediciones ni clasificar actos |
| Sistemas instalados | Especialidad (INS, HER, …) | Sustituir al núcleo |

Ids obsoletos como sistemas: `vinculador-de-procesos`, `planes-de-implementacion`.
