# 0002 — Transfer, item and connector schema

**Status:** accepted (transfer-first pivot, 2026-12-17)

## Context

A transfer needs a stable on-disk and API schema so snapshots, reviewed items, handoff packs and
destination-native artifacts stay consistent across UI, CLI, MCP and connectors.

## Decision

- `Transfer`: `schema_version`, `id` (`tr_<hex>`), `title`, `source_assistant`, `raw_markdown`
  (redacted, LF-normalized; for DigitalMate input this is the converted profile snapshot, never the
  whole backup), `status` (`draft|built`), `items[]`, `packs[]`, timestamps, `demo`.
- Items reuse the `MemoryRecord` schema (`mem_<hex>`) scoped to one transfer: kind, subject,
  statement, details, tags, scope (`work|personal|project:<slug>`), sensitivity
  (`normal|sensitive|private`), source (`assistant|export|manual|inferred`), evidence, confidence,
  timestamps, `expires_at`, `section`. Only active, unexpired items can enter packs.
- Packs (`SavedPack`, `pack_<hex>`) are immutable snapshots: request settings, selected/auto/manual
  IDs, excluded IDs, content, hash, estimates, source (`web|cli|mcp`).
- Source adapters:
  - **DigitalMate**: accepts a MemoryProfile JSON or DigitalMate Web backup envelope; extracts only
    `digitalmate.web.v2.memoryProfile.v1` (chats/settings ignored); converts to canonical snapshot
    Markdown. Destination artifact: MemoryProfile JSON built only from handoff-selected items.
  - **jiuwenswarm**: reads `USER.md`, project `MEMORY.md` and recent `daily_memory` Markdown; writes
    only `USER.md` via an explicit action with backup + marker-delimited append.
  - **Chinese assistants**: prompt kits emit canonical Chinese headings; parser aliases map them and
    `(推断)` to the canonical sections / inferred flag.
- Secret guard runs before first persistence (snapshots, accepted items, proposals none, imports,
  restore, token labels); detection is best-effort and documented as such.

## Consequences

- Connectors are pure transformations (jiuwenswarm has one explicitly bounded filesystem write), so
  they are unit-testable without third-party services.
- Nothing is written to a destination assistant automatically; the user clicks append/import/send.
