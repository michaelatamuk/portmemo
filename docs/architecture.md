# Architecture

Portmemo is a local context-transfer wizard. The implementation is deliberately small and layered
so the deterministic core can be tested without a database, network or UI.

## Layers and dependency direction

```text
core  ←  store  ←  application  ←  api
                         ↑            ↑
                    connectors      interfaces (cli, mcp)
config (cross-cutting; only reads environment)
```

- **`core`** (imports nothing from other Portmemo packages): domain models, snapshot parser,
  secret guard, sensitivity hints, eligibility policy, pack ranking/composer/renderer, search
  scoring, backup crypto/archive validation, prompt kits, errors/clock/ids.
- **`store`** (core + config): validated home paths, atomic files with retries, audit hash chain,
  serialization, journaled transaction coordinator with OS lock/recovery, disposable SQLite index.
- **`connectors`** (core only): DigitalMate MemoryProfile/backup conversion + destination profile
  builder; jiuwenswarm Markdown export and bounded `USER.md` append with backup.
- **`application`** (core + store + connectors + config): use cases — transfers, handoff
  preview/save/native export, tokens, backup/restore, export/import, audit queries, optional AI
  endpoint, onboarding/demo, SDK-independent MCP tool logic.
- **`api`** (application + core + connectors + config; never interfaces): FastAPI factory, one outer
  `SecurityMiddleware` (headers → Host → API bearer → CSRF → body caps), uniform error shape,
  routes, bundled static PWA, optional MCP mount supplied by interfaces.
- **`interfaces`** (api + application + core + config): Typer CLI (serve, init, import, handoff,
  export, backup, restore, mcp stdio, doctor, reindex) and the MCP adapter (official Python SDK;
  stateless JSON streamable HTTP + stdio).

Contracts are checked by `import-linter` in `pyproject.toml`; structural guards live in
`tests/test_layout.py`. Interfaces may compose application use cases directly, but never bypass
the transactional workspace coordinator.

## Data flow

```text
prompt kit ──copy──▶ old assistant ──paste/export──▶ parse preview (no writes)
                                                         │
                                              review / choose / edit
                                                         ▼
                        build_transfer ──▶ Workspace transaction ──▶ vault/transfers/<tr>.json
                                                         │                    │
                                              handoff pack / native export   ├─ state/tokens.json (hashes)
                                                         ▼                    ├─ state/audit.jsonl (hash chain)
                                     UI copy · download · MCP token ──────────┘
```

- **Files are durable truth** (`state/*.json|jsonl`, `vault/transfers/<tr_id>.json`); SQLite is
  rebuilt after each committed mutation (`vault/transfers` + `items` tables + meta revision).
- **Transactions:** OS advisory lock → load state → mutate in memory → write `state/journal.json` →
  apply writes/deletes atomically (temp + fsync + replace) → rebuild index → remove journal.
  Recovery on open rolls any interrupted transaction forward.
- **Delete transfer:** removes the transfer, revokes its MCP tokens, writes a content-free audit
  event. Saved handoffs live inside the transfer file.
- **MCP:** `/mcp` is wrapped by an auth/rate-limit ASGI adapter; every request needs a valid
  read-only token bound to one built transfer. Tokens are SHA-256 hashed at rest, shown once, and
  tools revalidate the bearer from the SDK request context. The transport uses stateless JSON
  responses so it behaves reliably behind Cloudflare/Caddy. Tool allowlist: `get_context`,
  `search_items` — no write/config/delete tools.
- **Deployment:** local loopback by default; on the shared server, Caddy (Basic Auth) fronts the
  app on loopback and a Cloudflare quick tunnel exposes HTTPS; `/mcp` bypasses Basic Auth in favour
  of Portmemo bearer tokens. See `deploy/cloudflared.md` and ADR 0004.
- **PWA/UI:** `web/` is a React 19 + TypeScript + Vite 8 PWA built into
  `src/portmemo/api/static/dist/` (committed, so installed packages serve the UI without Node).
  VitePWA/Workbox precaches only the hashed shell/assets and falls back to `/index.html` for
  navigations, never `/api` or `/mcp`. The React app caches boot status/prompts and the New-transfer
  draft in `localStorage`, so an offline reload still opens the shell with an offline banner and an
  editable draft; parsing/building need the local server. `api/static.py` serves dist files and SPA
  fallbacks. Tests: Vitest for pure helpers, Playwright E2E (`web/e2e/app.spec.ts`) with trusted
  clicks, offline draft, and README screenshot capture.
- **DigitalMate experience (GUI):** primary routes render inside a simulated DigitalMate phone
  shell (BeeBou avatar, warm paper/terracotta theme, bottom tabs Import / Memory / History /
  Service): `/` Import flow (source picker → tailored prompt + provider link → paste → review →
  add), `/memory/:id` DigitalMate "About you" memory sheet, `/history` removable import history.
  Technical tools live in a separate developer console under `/service` (MCP tokens, import
  sessions/handoff packs + AI polish, audit/backup/settings). After a real import,
  `GET /api/transfers/{id}/integrate/digitalmate` runs the deterministic DigitalMate memory
  mapper (`connectors/digitalmate.build_digitalmate_memory`) and returns the populated
  `MemoryProfile` with per-section item tracing; native DigitalMate writes plug into that mapping.
- **First-run behaviour:** a fresh workspace is auto-provisioned with the fictional sample so the
  GUI always opens inside DigitalMate, never on a landing page. The bundled UI reads prompts and
  status from cache when offline and keeps the Import draft locally.
- **Optional AI:** `application/ai_endpoint.py` holds the off-by-default guarded egress helper. Only
  two explicit user actions use it: Test connection (fixed “Reply with OK”, no user data) and
  Polish this handoff with AI (selected handoff text only; refused for handoffs containing private
  items; returns an unsaved, secret-redacted, reviewable copy; audits `egress.test` /
  `egress.ai_polish` metadata only).

## Structural rules

- Top-level `src/portmemo` modules are allowlisted (`__init__`, `__main__`, `config`, `version`).
- Every Python package has `__init__.py`; no junk-drawer package names (`utils`, `common`, `shared`,
  `helpers`, `misc`, `stuff`).
- Every durable write goes through `Workspace.session()`; no route or CLI command writes files
  directly.
- Connectors are deterministic, unit-tested transformations; the jiuwenswarm `USER.md` append is
  the only write outside the Portmemo home, guarded by explicit user action, backup and fixed path.
