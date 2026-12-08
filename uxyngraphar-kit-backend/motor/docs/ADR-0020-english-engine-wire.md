# ADR 0020 — English engine wire (finish ADR-0017)

- **Status:** accepted (kit 1.12.0)
- **Extends:** ADR 0017

## Context

ADR 0017 made public contracts English-canonical with Spanish 1.x aliases, but the engine still used Spanish as the *internal* wire: facade filenames, CLI argparse tokens, MCP tool registry names, and panel handler paths. That left Spanish as implementation, not alias-only.

## Decision

1. **Facades and flat imports:** English module names are canonical; Spanish names remain thin shims that re-export the English module.
2. **CLI / MCP / panel:** parsers, tool registries, and route tables use English tokens; Spanish is accepted only via alias maps (`cli_aliases`, `mcp_aliases`, `api_aliases`) that normalize **to English**.
3. **Frozen 1.x boundaries from ADR 0017 remain:** governance protocol v1, `.uxyngraphar/` disk layout, product act IDs, installer asset names, and locale pack copy.

## Consequences

- Engine code and filenames read as English ASCII end-to-end.
- Existing Spanish CLI/MCP/API clients keep working through aliases for all of 1.x.
- Version **1.12.0**.
