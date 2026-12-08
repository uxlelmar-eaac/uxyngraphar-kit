# ADR 0018 — Núcleo de proceso en el motor (vinculador + planificador)

- **Estado:** aceptado (kit 1.10.0)
- **Relacionado:** ADR 0016 (núcleo inmutable / agentes), ADR 0017 (código EN + i18n)

## Contexto

Se diseñaron `vinculador-de-procesos` y `planes-de-implementacion` como sistemas de gobernanza de catálogo. Eso obligaba a instalarlos, versionarlos en el Mercado y apuntar `trabajar_con` a un id. El kit necesita esa capacidad **siempre**, en todo proyecto gobernado, sin depender del catálogo ni del instalador vacío.

## Decisión

1. El **vinculador de actos** y el **planificador de implementación** viven en el motor (`modules/process/`), no en `governance-systems/<id>/`.
2. Se aplican en cada pedido vía el bloque de agentes (`generate.AGENT_BLOCK`) **antes** de los sistemas opcionales del flujo.
3. Artefactos de proyecto: `.uxyngraphar/proceso/` (`MAPA-DE-VINCULOS.md`, `PLANES.md`, `planes/`, `ajustes.uxyn.json`), protegidos como núcleo.
4. CLI: `uxyngraphar vinculador …`, `uxyngraphar plan …`. MCP: `route_act`, `link_map`, `list_plans`, `plan_status`, `next_plan_step`, `approve_plan`, `advance_plan`.
5. Los ids de catálogo `vinculador-de-procesos` y `planes-de-implementacion` quedan **obsoletos como sistemas**; no se reintroducen en el kit.

## Consecuencias

- No hay manifiesto, integridad de sistema ni `read_system` para estas capacidades.
- `trabajar_con` deja de ser el “sistema base del kit”; el base es el núcleo motor.
- Presets que apuntaban `trabajar_con: vinculador-de-procesos` deben migrarse (fuera del alcance de este ADR si viven solo en casas locales).
- El planificador no autoriza ediciones por sí solo: los lotes siguen yendo a `instrucciones-aprobadas` cuando ese sistema está instalado.
