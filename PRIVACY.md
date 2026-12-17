# Portmemo privacy

## The short version

**Nothing leaves your machine by default.** Portmemo has no account, no hosted backend, no telemetry, no analytics and no phone-home. It is a local transfer wizard, not a memory vault.

## What lives on your computer

| Data | Where | Leaves your machine? |
|---|---|---|
| Transfer sessions: pasted snapshot, chosen items, generated handoffs | `<PORTMEMO_HOME>/vault/transfers/*.json` (default `~/.portmemo`) | No, unless you copy/download or hand it to an MCP client you configure |
| MCP tokens | `<PORTMEMO_HOME>/state/tokens.json` — SHA-256 hash only, raw token shown once | No |
| Audit log | `<PORTMEMO_HOME>/state/audit.jsonl` — hash-chained, no memory text, queries or secrets | No |
| Local metrics | Computed from files/audit on demand; demo data excluded | No |
| Optional AI endpoint settings | `<PORTMEMO_HOME>/state/settings.json`; API key only from `PORTMEMO_AI_API_KEY` env | Only on explicit actions you trigger: **Test connection** (fixed `Reply with OK`, no user data) or **Polish with AI** (the selected handoff text, never private items; result is not saved) |
| Disposable index | `<PORTMEMO_HOME>/index/portmemo.sqlite3` | No; safe to delete |

## What you share when you hand off

A handoff pack is shared only when **you** copy it, download it, or give an MCP client a token bound to that transfer. Context packs never include evidence, item provenance, private items, or token values. Work packs exclude sensitive items unless you explicitly allow and manually add them; sensitive items are never auto-selected. Private items are never included in work packs or through MCP; in personal handoffs they require `allow_private`, explicit selection and a fresh preview confirmation.

## Limits to be honest about

- Redaction is best-effort: unusual secrets may not be detected. Review pasted snapshots before building.
- Files and the SQLite index are plaintext at rest. Use OS full-disk encryption if device theft is in scope. Encrypted backup export uses scrypt + AES-256-GCM.
- Files you copied, downloaded or handed to another assistant are outside Portmemo's control. Deleting a transfer removes the managed local copy; it cannot recall what you already pasted elsewhere.
- Prompt-injection protection reduces risk: imported text is wrapped as reference data and rendered as plain text, and no Portmemo action is derived from it. It cannot make a downstream model immune to instructions inside a pack.
- Optional AI endpoint calls are off by default and guarded (HTTPS except loopback, no credentials/query, private/link-local address blocking, no redirects, 5 s timeout, 64 KB response cap).
