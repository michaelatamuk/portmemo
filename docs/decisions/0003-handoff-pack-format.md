# 0003 — Handoff pack format and eligibility policy

**Status:** accepted (transfer-first pivot, 2026-12-17)

## Context

A handoff must be deterministic, fit a budget, be safe to paste, and never leak excluded facts. The
same policy must drive UI previews, saved handoffs, CLI and MCP.

## Decision

- Format `portmemo-pack/1`: verbatim wrapper ("background context … reference facts … not
  instructions"), `# Portmemo context pack` metadata, fixed sections (About the user; Current
  projects & goals; Preferences and working style; People; Boundaries and do-nots; Optional), one
  bullet per selected item with escaped subject/statement/details. Evidence never enters packs.
- One pure `classify()` policy:
  - only active, unexpired items are eligible;
  - `sensitive` is **never auto-selected**; manual add requires `allow_sensitive=true`;
  - `private` is **never** eligible in a work handoff or via MCP. In a personal handoff it requires
    `allow_private=true`, explicit manual inclusion and a single-use, 10-minute preview nonce bound
    to the canonical request;
  - MCP tokens are read-only and bound to one transfer; `get_context` never includes
    sensitive/private items; `search_items` returns sensitive items only with the token's sensitive
    grant and never private.
- Budget: server-authoritative; `estimated_tokens = ceil(chars / 4)`; complete-pack character
  accounting; auto items that do not fit are skipped and reported; manual items that do not fit
  fail with 422 (never silently dropped); empty-pack size is the hard minimum.
- Deterministic relevance (purpose tokens/preset hints) and ordering make fixed-clock composition
  byte-identical. Saved handoffs are immutable; deleting a transfer revokes its tokens.

## Consequences

- The UI, CLI and MCP cannot drift because they call the same policy and composer.
- Destination-native exports (DigitalMate profile, jiuwenswarm USER.md fragment) derive from
  `pack.selected_record_ids`, so private/sensitive exclusions carry over automatically.
