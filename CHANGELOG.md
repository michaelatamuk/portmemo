# Changelog

## v0.3.0 — 2026-12-17

DigitalMate-first product experience.

### Changed

- **The GUI is now a working DigitalMate preview, not a standalone site.** It renders inside a simulated DigitalMate phone (bee avatar, warm paper palette, terracotta accent, bottom tab bar) and drops the landing page / onboarding marketing screens. A fresh workspace opens directly inside DigitalMate with the fictional sample profile provisioned automatically.
- **Import flow redesigned for DigitalMate:** choose a source assistant from provider cards → copy the tailored migration message and open the assistant → paste the reply in a chat-style composer → review memory cards with safe defaults and inline editing → live “DigitalMate will remember” preview → **Add to DigitalMate memory** → success sheet with the populated memory profile.
- **Memory tab:** renders DigitalMate’s “About you” memory sheet — avatar, name, headline, personality pill, tags, summary and sections (Background, Communication style, Interests and preferences, Current focus, People, Boundaries and do-not-say, Tools and environment, Health and dietary, Other things to remember, Private — only you), populated from the real import.
- **History tab:** imports shown as “Assistant → DigitalMate” with view-memory and remove actions.
- **Service tab:** moved MCP/agent tokens, import sessions/handoff packs, audit log, encrypted backup, AI endpoint settings and the optional **Polish with AI** action behind a separate developer console, so the primary surface stays a DigitalMate user experience.
- **README deleted and rewritten from scratch** as a 2026 product README: what Portmemo is for assistants and DigitalMate, the user flow, supported sources, privacy, quick start and development. Added `CREDITS.md` for BeeBou artwork (DigitalMate Web, Apache-2.0).

### Added

- **`GET /api/transfers/{id}/integrate/digitalmate`** — maps every imported item into DigitalMate memory sections (private items isolated) and returns the populated `MemoryProfile` plus tracing for each section. Backed by `connectors.digitalmate.build_digitalmate_memory` and covered by tests.
- Provider metadata + live client-side DigitalMate section preview (`web/src/lib/dm.ts`), BeeBou components (`web/src/components/Dm.tsx`), phone shell (`web/src/components/Layout.tsx`), new `dm.css`.
- Import titles now use the destination label (`ChatGPT → DigitalMate — 17 Dec 2026`); demo transfer title clarified as fictional sample.

### Fixed

- Web API client now sends `Content-Type: application/json` + `X-Portmemo-Client` on every write, including bodyless DELETE/action requests (history removal, token revoke, etc.).

## v0.2.0 — 2026-12-17

Engineering-debt release: the UI is now the React/Vite PWA promised in the plan, with browser E2E, coverage gate, a real SDK MCP client test and a working optional AI feature.

### Changed

- **UI rewritten in React 19 + TypeScript + Vite 8** (`web/`), built to `src/portmemo/api/static/dist/` by `npm run build` and committed so `pip install -e .` still serves the UI without Node. VitePWA (Workbox) precaches only the shell/assets; `/api` and `/mcp` are never cached. Playwright drives system Edge locally and Chromium in CI.
- **Offline PWA:** shell + boot cache + locally persisted New-transfer draft survive an offline reload; an offline banner explains that parsing/building need the local server. Drafts resume when back online.
- Python coverage gate (`fail_under = 67`, branch coverage) wired into CI on Ubuntu and Windows.

### Added

- **Optional AI polish:** with the off-by-default AI endpoint enabled, a built handoff has “Polish with AI”. It sends only that handoff’s selected text (private-containing handoffs are rejected), returns a reviewable/editable copy without saving or changing anything, redacts detected secrets from output, caps input/output, and audits `egress.ai_polish` without content. Tested with mocked transport (no real egress).
- **Official MCP SDK client test** (`tests/test_mcp_sdk.py`): spawns a real server, performs streamable-HTTP initialize / tools/list / `get_context` / `search_items` via `mcp.client`, asserts private and sensitive items are absent from the context pack, then revokes the token and asserts rejection.
- **Playwright E2E in repo + CI** (`web/e2e/app.spec.ts`, `web/playwright.config.ts`): first-run demo, trusted-click parse/review/build, secret/inferred defaults, second personal handoff, agents/settings, and offline draft test; writes README screenshots to `docs/images/` uploaded as a CI artifact.
- **Vitest + Testing Library** tests for draft helpers, candidate acceptance defaults, edits and offline boot/draft cache.
- CI web job: `npm ci`, typecheck, Vitest, build, committed-bundle drift check, Playwright Chromium install, E2E, screenshot artifact.

### Fixed

- Form `change` handlers no longer re-render and replace buttons mid-click (React UI avoids the old static-SPA bug by design).
- README screenshots regenerated from the React UI by the E2E suite.

## v0.1.3 — 2026-12-17

### Added

- **DigitalMate first message (.md)** export for chat handoff: adds a reference-data header and enforces a 30,000-byte UTF-8 cap (headroom under native `message.send` 32 KiB); oversized packs return `handoff_too_large_for_digitalmate` with a budget hint.
- PWA PNG icons (`icon-192.png`, `icon-512.png`, `icon-maskable-512.png`) in the manifest, `apple-touch-icon` and service-worker shell cache.

### Changed

- Removed dead modules (`store/frontmatter.py`, `core/dedupe.py`); docs record DigitalMate native/web memory findings and the jiuwenswarm agent-server protocol limitation.
- Full trusted-click browser E2E verified (new transfer → parse → build → second handoff; zero console errors).

## v0.1.2 — 2026-12-17

### Fixed

- **Real mouse clicks on form action buttons.** Editing a field triggered a `change` event that re-rendered the whole view on blur, replacing the button before its `click` fired. This made **Parse answer** (and handoff controls after editing inputs) fail with a real mouse click while synthetic JS clicks worked. Form `change` handlers now update state in place; handoff settings refresh the preview without replacing the clicked button. Verified with Playwright trusted clicks (`ui_click` / browser smoke, zero console errors).
- Refreshed README screenshots after the encoding and click fixes.

## v0.1.1 — 2026-12-17

### Fixed

- Repaired corrupted Unicode punctuation in the bundled UI (`—`, `·`, `→`, `●` rendered as mojibake after an encoding mistake). Verified in a real browser against the served app.
- Parser no longer warns "answer may be truncated" for a normal complete final bullet; only an unfinished bullet (no terminal punctuation) triggers the warning.
- MCP transport made stateless JSON so picks work reliably behind Cloudflare/Caddy (from the v0.1.0 deployment line; included here for completeness).

### Added

- README screenshot gallery (`docs/images/home.png`, `import-review.png`, `transfer.png`, `agents.png`, `settings.png`) captured with Playwright + system Edge against fictional demo data; browser smoke exercised demo, transfer preview, MCP token creation, parse/review, agents and settings pages with zero console errors.
- `deploy/portmemo-start.sh` restart helper, ADR 0001–0004, `docs/architecture.md`, `CONTRIBUTING.md`.

## v0.1.0 — 2026-12-17

First public transfer-first release.

### Added

- **Transfer wizard:** prompt card with copy button, paste-and-parse flow, review/choose candidates, build handoff, saved handoff history, delete/clear transfer sessions.
- **Prompt kits (`prompts/`):** canonical English prompt; ChatGPT, Claude, Gemini, Meta Muse, Copilot and evidence variants; Chinese canonical prompt plus Kimi, Doubao (豆包), Qwen (千问), Yuanbao (元宝), Wenxiaoyan (文心/文小言) and Xiaoyi (小艺) variants.
- **Parser:** canonical 10-section Markdown parser with Chinese heading aliases, `(inferred)` / `(推断)` detection, nested bullets, multiline bullets, unknown-section review candidates, optional JSON input.
- **Secret guard:** best-effort redaction of passwords, API tokens, private keys, Luhn-valid payment cards and US SSNs before persistence.
- **Handoff packs:** deterministic composer, purpose relevance, whole-pack budget (`~4 chars/token`), server-authoritative preview, private confirmation nonce, copy/download Markdown and JSON.
- **Connectors:**
  - DigitalMate MemoryProfile JSON / DigitalMate Web backup → Portmemo; Portmemo → `digitalmate-profile.json` MemoryProfile export (only handoff-selected items).
  - jiuwenswarm `USER.md` / project `MEMORY.md` / `daily_memory` → Portmemo; Portmemo → merge-ready Markdown plus one-click append to local `USER.md` with backup.
- **Agents:** `/mcp` streamable HTTP (stateless JSON) with read-only tokens bound to one transfer, rate limits, per-request auth, revocation; `get_context`, `search_items`; stdio mode.
- **Storage:** plain JSON files as source of truth, OS-lock + journaled transactions, roll-forward recovery, disposable SQLite index rebuilt on every commit.
- **Data controls:** JSON/Markdown export, merge import, password-encrypted backup/restore (scrypt + AES-256-GCM, bounded archive validation, tokens revoked on restore).
- **Security:** Host allowlist, CSRF header + Origin checks, body caps, CSP/security headers, `no-store` API/MCP, guarded optional AI endpoint (off by default), hash-chained content-free audit log.
- **UI/CLI:** bundled responsive static PWA served by the app; `portmemo serve/init/status/import/handoff/export/backup-cmd/restore/mcp/doctor/reindex`.
- **Docs/deploy:** README, PRIVACY, SECURITY, docs/integrations, ADRs 0001–0004, docs/critiques, `deploy/cloudflared.md`, `deploy/portmemo-start.sh`.

### Fixed during 0.1

- MCP behind Cloudflare/Caddy switched from SSE to stateless JSON responses to avoid proxy hangs.
- Host allowlist accepts bare public hostnames and `host:port` forms behind tunnels; `PORTMEMO_ALLOWED_ORIGINS` handles HTTPS CSRF origin checks.
- Cross-platform typing/locking fixes for CI on Linux and Windows.
- Python 3.12 support for the server runtime.

### Known limitations

- Native HarmonyOS DigitalMate import is a future option (shared MemoryProfile JSON contract exported now).
- Static SPA UI instead of React/Vite; no Playwright screenshot suite yet.
- Quick tunnels are ephemeral and `nohup` processes are not systemd units.
- Secret detection best-effort; files plaintext at rest.
