# 0001 — Transfer sessions live in plain files; SQLite is disposable

**Status:** accepted (transfer-first pivot, 2026-12-17)

## Context

Portmemo is a local context-transfer wizard, not a memory vault. A transfer session consists of a
pasted snapshot, reviewed items and generated handoff packs. It must survive crashes, be inspectable
without Portmemo, and be deletable as a unit. SQLite is useful for listing/filtering but must never
become the only copy.

## Decision

- Durable state is plain UTF-8 JSON under `<PORTMEMO_HOME>`:
  - `vault/transfers/<tr_id>.json` — one transfer session (snapshot, items, packs);
  - `state/profile.json`, `state/tokens.json`, `state/settings.json`, `state/audit.jsonl`.
- SQLite (`index/portmemo.sqlite3`) is a disposable cache rebuilt from files after every committed
  mutation and whenever its recorded revision/schema does not match.
- Every operation runs under an exclusive per-home OS lock plus a journaled roll-forward
  transaction (`state/journal.json`). All managed paths come from validated IDs and fixed folders.
- Deleting a transfer removes its file, revokes tokens bound to it and writes a content-free audit
  event. Old exports/backups and filesystem slack are outside Portmemo's reach.

## Consequences

- Deleting the index is always safe; a crash mid-transaction recovers on the next open.
- Single-user, single-process semantics with cross-process serialization for CLI, server, stdio MCP.
- No memory vault: sessions are working copies; the user decides when to delete them.
