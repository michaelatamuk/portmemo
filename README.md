# Portmemo

[![CI](https://github.com/michaelatamuk/portmemo/actions/workflows/ci.yml/badge.svg)](https://github.com/michaelatamuk/portmemo/actions/workflows/ci.yml)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-1f6feb)
![License MIT](https://img.shields.io/badge/license-MIT-2ea043)
![Status v0.1.0](https://img.shields.io/badge/status-v0.1.0-1f5c4a)

**Portmemo moves your context from one AI assistant to another — cleanly, safely, and without becoming another memory silo.**

Portmemo is a local context-transfer wizard, not a memory vault. You paste what an old assistant knows about you, choose what moves, and get a clean, budgeted handoff pack for the next assistant. Transfer sessions are local working copies you can delete at any time. MCP tokens are read-only and bound to one built transfer.

## What it does

1. **Copy a prompt** into the AI you have been using (ChatGPT, Claude, Gemini, Meta Muse, Copilot, or a custom assistant).
2. **Paste the answer** back. Portmemo parses the Markdown snapshot, flags `(inferred)` bullets and removes likely secrets before storing anything.
3. **Choose what moves.** Only explicit, normal-sensitivity items start checked. You can edit, keep or drop each item; sensitive, inferred and secret-flagged items start unchecked.
4. **Build a handoff** for the new assistant: destination, purpose, work/personal context, token budget. `private` is never included in work handoffs; `sensitive` is never auto-selected; personal packs need a fresh preview confirmation for private items.
5. **Copy, download, or hand off over MCP** (`get_context`, `search_items`). Delete the transfer when done — tokens bound to it stop working.

## Screenshots (fictional demo data)

| Home | Import review — choose what moves |
| --- | --- |
| ![Home](docs/images/home.png) | ![Import review](docs/images/import-review.png) |

| Transfer session — built handoff & new handoff | Agents — MCP connections |
| --- | --- |
| ![Transfer](docs/images/transfer.png) | ![Agents](docs/images/agents.png) |

Captured against the bundled UI with the fictional Maya demo via Playwright + system Edge (zero
console errors; token creation and parse/review flows exercised in a real browser).

## Quick start (Windows PowerShell)

```powershell
cd C:\Workspace\openjiuwen-trc\portmemo
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\portmemo.exe serve
```

Open **http://127.0.0.1:8765**. No Node build is needed for the bundled UI. `portmemo init --demo` seeds a clearly fictional Maya transfer for exploration.

For development, set `PYTHONPATH` to empty before running commands (a global `PYTHONPATH` can shadow packages), and use `PYTHONUTF8=1`.

## CLI

```text
portmemo serve [--host 127.0.0.1 --port 8765] [--no-mcp]
portmemo init [--demo]
portmemo status
portmemo import snapshot.md --from chatgpt --to claude --purpose "New work project" [--accept-ready]
portmemo handoff tr_... --to claude --purpose "New work project" --budget 1500 [--save] [--out pack.md]
portmemo export --format json|markdown --out portmemo-export
$env:PORTMEMO_BACKUP_PASSWORD = "..."; portmemo backup-cmd --out backup.json
$env:PORTMEMO_BACKUP_PASSWORD = "..."; portmemo restore backup.json --confirm replace
portmemo mcp --stdio [--transfer tr_...] [--allow-sensitive]
portmemo doctor
portmemo reindex
```

## Native connectors and Chinese sources

- **jiuwenswarm → Portmemo:** web UI `Load from local jiuwenswarm` reads `USER.md`, project `MEMORY.md` and recent `daily_memory` files (path from `PORTMEMO_JIUWENSWARM_HOME` / `JIUWENSWARM_DATA_DIR`, default `~/.jiuwenswarm`). No core changes, no session scraping.
- **Portmemo → jiuwenswarm:** every handoff downloads a merge-ready `jiuwenswarm-handoff.md` (`USER.md`/`MEMORY.md` fragment plus chat-ready pack), and a built handoff has an explicit **Append to local jiuwenswarm USER.md** action that backs up `USER.md` first and appends a marker-delimited Portmemo section atomically.
- **DigitalMate → Portmemo:** paste a DigitalMate profile JSON or DigitalMate Web backup JSON; only the memory profile is converted.
- **Portmemo → DigitalMate:** every handoff downloads a `digitalmate-profile.json` in the MemoryProfile contract accepted by DigitalMate's *Import profile* flow (only handoff-selected items; private never), plus a `DigitalMate first message (.md)` chat handoff capped at 30,000 bytes for native `message.send` (≤32 KiB) or attachment.
- **Chinese sources:** prompt kits in `prompts/` for Kimi, Doubao (豆包), Qwen (千问), Yuanbao (元宝), Wenxiaoyan (文心/文小言), Xiaoyi (小艺) plus a Chinese canonical prompt; parser accepts Chinese section headings and `(推断)`/`（推断）`.

Details and market notes: [docs/integrations.md](docs/integrations.md).

## MCP for agents

Each token is bound to one transfer session, read-only, hashed at rest and revocable. Create one in a built transfer's **Hand off to an agent** section.

- **HTTP:** `POST/GET http://127.0.0.1:8765/mcp` with `Authorization: Bearer <token>` and `Accept: application/json, text/event-stream`.
- **Stdio:** `portmemo mcp --stdio --transfer tr_...` (local OS trust; not token-scoped).

Tools:

- `get_context(purpose, destination="generic", budget=None, budget_mode="tokens", pack_type="work")` — freshly composed handoff pack from this transfer; private/sensitive items are never included.
- `search_items(query, scope=None)` — search this transfer's curated items; private never returned; sensitive only with the token's sensitive grant.

There are no write, delete, proposal or config tools. A coding agent cannot change your data.

## Privacy and security

- **Nothing leaves your machine by default.** No account, telemetry or phone-home. Outbound calls happen only for the explicit optional AI-endpoint test.
- Vault files are plaintext JSON files under `~/.portmemo` (or `PORTMEMO_HOME`); SQLite is a disposable index rebuilt after every committed mutation. Use OS full-disk encryption for at-rest device protection.
- Local writes require `X-Portmemo-Client: web` plus JSON content type and same-origin checks. Host allowlist, CSP/security headers, body limits, path validation and `no-store` on API/MCP responses are enforced.
- Remote/LAN binding requires `PORTMEMO_AUTH_TOKEN`, `PORTMEMO_ALLOWED_HOSTS` and either `PORTMEMO_TLS_TERMINATED=1` behind a TLS proxy/tunnel or explicit `PORTMEMO_ALLOW_INSECURE_LAN=1`. Prefer a TLS tunnel to loopback.
- Secrets: likely passwords, tokens, private keys, payment cards and SSNs are redacted before snapshot persistence; this is best-effort, not a guarantee.
- MCP tokens are shown once, stored only as SHA-256 hashes, rate-limited, and revoked when the transfer is deleted.

See [docs/plan.md](docs/plan.md), [PRIVACY.md](PRIVACY.md), [SECURITY.md](SECURITY.md) and [docs/critiques.md](docs/critiques.md).

## Project shape

```text
src/portmemo/core/          pure rules: models, parser, secret guard, pack policy/composer, crypto
src/portmemo/store/         validated paths, atomic files, journaled coordinator, disposable SQLite index
src/portmemo/application/   use cases: transfers, tokens, backup, export, MCP service, onboarding/demo
src/portmemo/api/           FastAPI app, middleware, routes, bundled static UI
src/portmemo/interfaces/    CLI and MCP adapter
prompts/                    canonical migration prompt + assistant variants
docs/                       plan, critiques, project sheet
```

## Status — v0.1.0 (transfer-first)

Released and deployed. **CI is green on Ubuntu and Windows** (ruff, mypy, import-linter, 13 pytest tests, gitleaks). The transfer flow works locally and on a remote deployment behind Caddy Basic Auth + Cloudflare quick tunnel; MCP `get_context` / `search_items` were verified end-to-end (including revocation → 401).

Working today:

- prompt kits (English + Chinese for Kimi, Doubao, Qwen, Yuanbao, Wenxiaoyan, Xiaoyi) and a deterministic Markdown snapshot parser;
- secret guard, review UI with safe defaults, work/personal policy, budgeted handoff packs;
- DigitalMate MemoryProfile import/export, jiuwenswarm read + append to `USER.md` with backup;
- MCP streamable HTTP (stateless JSON) with read-only per-transfer tokens, plus stdio;
- journaled plain-file storage, disposable SQLite index, export/import, encrypted backup/restore, audit;
- CLI, bundled static PWA, demo data (fictional Maya), deployment helper `deploy/portmemo-start.sh`.

Known limits (honest):

- Native HarmonyOS DigitalMate memory import is a future option; Portmemo emits the shared MemoryProfile JSON accepted by DigitalMate Web.
- The bundled UI is a dependency-free static SPA rather than React/Vite. A real-browser smoke pass and README screenshots were captured locally with Playwright + Edge; browser e2e is not yet part of CI.
- Quick-tunnel deployments get a new hostname on tunnel restart and are not systemd units (use the restart helper; a named tunnel is the stable path).
- Secret detection is best-effort; vault files are plaintext at rest (use full-disk encryption).

Published as **v0.1.0** — see [CHANGELOG.md](CHANGELOG.md) and the [release notes](https://github.com/michaelatamuk/portmemo/releases/tag/v0.1.0). Everything is local-first and MIT licensed.
