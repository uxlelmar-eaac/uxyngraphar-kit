# Proceso núcleo del motor

El kit incluye un **núcleo de proceso** siempre activo (ADR-0018 + ADR-0019): ciclo nativo de trabajo con IA en lenguaje natural. No son sistemas de gobernanza instalables.

```text
NL → clasificar → (PRE si ambiguo) → ruta → PLN / INS / HER → ejecutar → verificar-cierre → ESTADO + PENDIENTES
```

## Vinculador

```bash
uxyngraphar vinculador clasificar --texto "…" [--repo .] [--json]
uxyngraphar vinculador ruta --acto planificar [--repo .] [--json]
uxyngraphar vinculador mapa [--escribir] [--repo .] [--json]
```

- Clasifica el pedido (heurísticas deterministas) en un `acto` canónico.
- Si la confianza es baja o hay dudas → clarificación (`PRE-*`), no improvisar.
- Capa 1: destino motor (`planner`, `instructions`, `tools`, `inbox`…) o sistema instalado.
- Capa 2: sistemas de catálogo del proyecto por momento (si existen).

## Planificador · Instrucciones · Herramientas

```bash
uxyngraphar plan nuevo|aprobar|siguiente|avanzar|derivar-lote|cerrar …
uxyngraphar instruccion nuevo|aprobar|contexto|cerrar|listar|estado …
uxyngraphar herramienta proponer|promover|retirar|listar …
```

- `PLN-*` en `.uxyngraphar/proceso/planes/`; `derivar-lote` abre un `INS-*` en propuesta.
- `INS-*`: contrato de ejecución (anclas, acto, R-16). Aprobar exige `--humano`.
- `HER-*` / `PRO-*`: atajos de procedimiento del proyecto (no sustituyen sistemas de dominio).

## Clarificación · Sesión · Cierre · Bandeja · Áreas

```bash
uxyngraphar pregunta abrir|listar|resolver|descartar …
uxyngraphar estado-sesion [--escribir]
uxyngraphar verificar-cierre [--json]
uxyngraphar pendientes [--json]
uxyngraphar area nuevo|listar|indice …
```

- `ESTADO.md` / `PENDIENTES.md` / `AREAS.md` bajo `.uxyngraphar/proceso/`.
- Antes de terminar un turno: `verificar-cierre` (R-16).

## Separación de roles

| Capacidad | Hace | No hace |
|-----------|------|---------|
| Núcleo motor | Cómo se trabaja con la IA (ciclo NL) | Imponer dominios (UI, pagos, legal…) |
| Sistemas de catálogo | Qué se gobierna en *este* proyecto | Sustituir el ciclo nativo |

Ids obsoletos como *orquestación* de catálogo: `vinculador-de-procesos`, `planes-de-implementacion`, `instrucciones-aprobadas`, `preguntas-de-clarificacion`, `revision-humana`, `herramientas-autorizadas` (runtime). Un `mapa-de-modulos` rico puede coexistir con el mapa mínimo `ARE-*` del motor.
