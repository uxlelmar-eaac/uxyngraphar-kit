# ADR 0017 — Code in English ASCII + Runtime i18n with Locale Packs

- **Status:** accepted (kit 1.9.0; identifiers in 1.9.6; **internal wire finished in 1.12.0 / ADR-0020**)

## Context

`uxyngraphar-kit` originally mixed (1) a locale-specific product root (`spanish/`) with (2) Spanish identifiers, CLI verbs, panel API paths, MCP tool names, and inline UI copy. This blocks adding English and future languages without duplicating the engine, and conflicts with the adopted `idiomas-del-codigo` policy (`idioma_codigo: en`, `ascii_estricto: true`).

## Decision

1. **Single English-ASCII engine + ISO 639-1 locale packs (`locales/es`, `locales/en`, …).** Never duplicate engine code per language.
2. **All code and public contracts move to canonical English** (Python modules, JS views/functions, CLI verbs/flags/choices, panel `/api/*` paths, API error codes/actions, MCP tools/prompts/args, `UXYNGRAPHAR_*` env vars), keeping **Spanish aliases throughout the `1.x` series**.
3. **Stay on `1.x` (no `2.0.0` bump in this plan):** all 28+ existing governance systems declare `"motor": ">=1.0,<2"`.
4. **Six frozen `1.x` boundaries:**
   - Governance system protocol v1 (`sistema.uxyn.json`, `integridad.uxyn.json`, `*.uxyn.*`, `.uxyngraphar/sistemas-de-gobernanza/`, `_base/scripts/uxyn/` file names & v1 exports).
   - SemVer `motor` `1.x`.
   - User home disk layout (`~/.uxyngraphar/`, `ARCHIVOS.sha256`, `COOKIE = "uxyn_sesion"`).
   - Network HTTP wire contract `remoto.py` / `agente.py` ↔ `uxyngraphar-backend`.
   - Release asset `instalar-uxyngraphar.py`, integration marker `uxyngraphar-integracion`, and `uxyngraphar version` / `_autocomprobar` / `_casa migrar` contracts.
   - Existing CLI `--json` schemas and `pieza` stdout `pendiente:` prefix consumed by `uxyngraphar-backend`.
5. **Security sequencing (`UXYNGRAPHAR_HUMANO` / `UXYNGRAPHAR_HUMAN`):** `protecciones.py` emits `deny` rules for both env vars before any code accepts `UXYNGRAPHAR_HUMAN=1`; `uxyn_base.py` keeps `UXYNGRAPHAR_HUMANO` as sole v1 human token.
6. **MCP `tools/list`:** exposes the canonical EN tools by default (governance tools plus process-core tools from ADR-0018); `tools/call` accepts both EN and ES tool names/arguments/confirmation phrases; `UXYNGRAPHAR_MCP_LEGACY_TOOLS=1` opts in to listing ES aliases.
7. **`flujo.uxyn.json`:** dual-read (ES + EN keys and enum values) without silent rewrite on open; explicit migration updates `~/.uxyngraphar/huellas/` atomically.

## Consequences

- Adding a new UI/CLI language requires only a new `locales/<lang>/` pack with zero engine fork.
- Existing `1.8.x` installations upgrade smoothly (`autoactualizar`) and roll back safely (`usar 1.8.3`).
- `uxyngraphar-backend`, `uxyngraphar-landing`, and user CI workflows (`1.7.0+`) continue working without breaking changes.
