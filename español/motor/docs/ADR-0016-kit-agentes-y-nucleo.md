# ADR 0016 — Kit orientado a agentes locales, núcleo inmutable y uxyn solo en la web

- **Estado:** aceptado (kit 1.7.0)
- **Sucesor de:** la parte «uxyn en el kit» de ADR 0013; reorienta ADR 0015 (Taller)

## Contexto

El kit duplicaba el chat de uxyn (cliente de `/me/agente`) y presentaba el panel como un Creador chat-first («Taller»). Los agentes locales (Claude Code, Cursor, etc.) ya usan MCP e instrucciones; la prioridad es que el núcleo instalado en un repo sea verificable y que el MCP no sirva sistemas alterados.

## Decisión

1. **uxyn (chat) solo en la web.** El panel del kit no ofrece chat; `/api/agente/*` responde el error estable `uxyn_en_la_web`.
2. **Panel:** Inicio · Agentes · Conectar · MCP · Proyectos · Sistemas · Flujos · Cuenta. Crear/editar sistemas sin chat; IA de cuenta solo en la web (sin proveedor `servidor` en `ia_local`). MCP con escritura solo tras confirmación humana.
3. **Núcleo:** módulo `nucleo` con recibo externo en `~/.uxyngraphar/recibos/`, alertas locales, `diagnostico.avisos()` incluye sistemas alterados, MCP exige integridad antes de `leer_sistema`.
4. **Integración CI/pre-commit** de `verificar` por defecto al registrar un proyecto git (opt-out: `UXYNGRAPHAR_SIN_INTEGRACION=1`).

## Consecuencias

- Quien usaba uxyn solo desde el panel local debe abrir la web o un agente local + MCP.
- Clientes viejos del API local reciben un mensaje claro, no un 500.
- El protocolo de sistemas sigue en v1.
