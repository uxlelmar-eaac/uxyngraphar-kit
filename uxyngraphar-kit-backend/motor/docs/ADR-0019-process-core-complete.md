# ADR 0019 — Núcleo de proceso completo (ciclo nativo)

- **Estado:** aceptado (kit 1.11.0)
- **Sucesor de:** ADR 0018 (vinculador + planificador)

## Contexto

Con ADR 0018 el motor clasifica actos y planifica, pero el ciclo de trabajo con IA en lenguaje natural seguía incompleto: sin contrato de ejecución (`INS-*`), sin orientación de sesión, sin clarificación, sin cierre verificado, sin bandeja humana ni atajos autorizados. Esas piezas no deben ser sistemas de catálogo obligatorios: el instalador llega vacío y cada proyecto inventa sus propios “brujos” de dominio.

## Decisión

1. El **ciclo nativo** vive entero en `modules/process/` y `.uxyngraphar/proceso/`: clasificar → aclarar (`PRE-*`) → planificar (`PLN-*`) / herramientas (`HER-*`) / instrucciones (`INS-*`) → ejecutar acotado → verificar-cierre → ESTADO + PENDIENTES; mapa mínimo `ARE-*`.
2. Los sistemas de **catálogo** siguen siendo opcionales y de dominio; el núcleo los enruta en capa 2 si están instalados, sin imponerlos.
3. Ids de catálogo cuya *orquestación* pasa al motor quedan documentados como obsoletos para ese rol: `instrucciones-aprobadas`, `preguntas-de-clarificacion`, `revision-humana`, `herramientas-autorizadas` (runtime). Un `mapa-de-modulos` rico en catálogo puede coexistir con el mapa mínimo del motor.
4. La creación de sistemas (`crear` / `generar` / `_base`) no se acota: el kit sigue siendo plataforma para gobernanza de cualquier índole.

## Consecuencias

- Un proyecto sin sistemas instalados ya puede gobernar pedidos en lenguaje natural con el núcleo.
- El bloque de agentes (paso 0) describe el ciclo completo.
- Versión herramienta 1.11.0; protocolo de sistemas v1 intacto.
