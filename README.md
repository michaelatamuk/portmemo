# Portmemo

[![CI](https://github.com/michaelatamuk/portmemo/actions/workflows/ci.yml/badge.svg)](https://github.com/michaelatamuk/portmemo/actions/workflows/ci.yml)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-1f6feb)
![React 19](https://img.shields.io/badge/React-19-149eca)
![MCP ready](https://img.shields.io/badge/MCP-ready-995f4c)
![License MIT](https://img.shields.io/badge/license-MIT-2ea043)
![Version 0.3.0](https://img.shields.io/badge/version-0.3.0-2f7754)

<p align="center">
  <img src="docs/images/hero.png" width="100%" alt="Portmemo — memory import for AI assistants. Your new assistant should know you on day one." />
</p>

### Memory import for AI assistants.

**Your new assistant should know you on day one.**

Portmemo is the layer AI assistants embed to bring a user’s memory with them: from ChatGPT, Claude, Gemini, Meta Muse, Copilot, Kimi, Doubao, Qwen, Yuanbao, Wenxiaoyan, Xiaoyi, jiuwenswarm — from wherever they have been talking — into the assistant they are starting with.

The first integration is **DigitalMate**. The bundled web app is a working preview of that experience: a real DigitalMate surface where a user brings in what another AI knows about them, chooses what to keep, and watches it settle into DigitalMate’s own memory.

<p align="center">
  <img src="docs/images/import.png" width="290" alt="Bring your memory to DigitalMate" />
  <img src="docs/images/review.png" width="290" alt="Choose what DigitalMate remembers" />
  <img src="docs/images/memory.png" width="290" alt="DigitalMate memory after import" />
</p>
<p align="center">
  <img src="docs/images/done.png" width="290" alt="Memory imported" />
  <img src="docs/images/history.png" width="290" alt="Import history" />
  <img src="docs/images/service.png" width="290" alt="Portmemo Service" />
</p>

---

## One flow. Every assistant.

1. **Choose where you’ve been talking.** ChatGPT, Claude, Gemini, Meta Muse, Copilot, Kimi, Doubao, Qwen, Yuanbao, Wenxiaoyan, Xiaoyi, jiuwenswarm or an existing DigitalMate profile.
2. **Ask in one click.** Portmemo prepares the right migration message for that assistant. Copy it, jump to the assistant, paste, and bring the answer back. For assistants with an export or a local workspace, Portmemo reads it directly.
3. **Choose what DigitalMate remembers.** Every memory is shown as a card — editable, keepable, droppable. Inferred items are marked for confirmation, sensitive items are highlighted, and likely secrets are removed before the user ever sees them.
4. **Memory, in its place.** Portmemo maps the chosen memories into DigitalMate’s own memory sheet: **Background, Communication style, Interests and preferences, Current focus, People, Boundaries and do-not-say, Tools and environment, Health and dietary, Other things to remember** and a local-only **Private** section. The user lands on a ready DigitalMate that already knows them.

After import, DigitalMate shows what it remembers in **Memory**, keeps a removable **History** of what was brought in, and the import is real: the stored snapshot, the chosen memories and the mapping all come from the actual reply. Any write integrations into DigitalMate’s native stores plug straight into the same mapping.

---

## Built for assistants

Portmemo is a small, embeddable product made of three parts:

| Layer | What it gives an assistant |
|---|---|
| **Import engine** | Provider-tailored prompts, Markdown/JSON extraction, secret redaction, sensitivity hints, review rules and a deterministic memory mapper. |
| **Integration surface** | REST API and an embeddable import flow. First-class adapters for DigitalMate (`MemoryProfile`, profile/backup JSON, DigitalMate memory sections) and jiuwenswarm (`USER.md`, project memory, daily notes). |
| **Preview & service console** | The DigitalMate phone preview in this repo, plus MCP access, import-session inspection, audit, encrypted backup and an optional AI endpoint under **Service**. |

**DigitalMate memory model.** Imported memories populate the same `MemoryProfile` shape DigitalMate already uses — `name`, `headline`, `summary`, `tags`, `mbti`, `sections[]` — and every section is traceable to the item it came from. Private items are kept in a dedicated section on the device and are never exposed to agents.

**MCP for agents.** A user can grant a coding agent read-only access to one imported profile. The agent calls `get_context` and `search_items` with a scoped, revocable token; private memories never leave the device, and the token stops working the moment the import is removed.

---

## Supported sources

| Assistant | How Portmemo brings the memory in |
|---|---|
| **ChatGPT** | Ready-to-send migration message → paste reply |
| **Claude** | Project-aware migration message → paste reply |
| **Gemini** | Personal-context migration message → paste reply |
| **Meta Muse** | Muse-tailored migration message → paste reply |
| **Copilot** | Copilot-tailored migration message → paste reply |
| **Kimi** | Chinese Memory Space message → paste reply / export |
| **Doubao** | Chinese migration message (豆包记忆) → paste reply |
| **Qwen** | Chinese migration message (千问记忆) → paste reply |
| **Yuanbao** | Chinese migration message (元宝) → paste reply |
| **Wenxiaoyan** | Chinese migration message (文心/文小言) → paste reply |
| **Xiaoyi** | Chinese migration message (小艺) → paste reply |
| **DigitalMate** | Profile JSON or DigitalMate Web backup — read directly |
| **jiuwenswarm** | Local workspace (`USER.md`, project `MEMORY.md`, daily notes) — read directly |

Portmemo recognises both English and Chinese section headings and inferred markers (`(inferred)` / `(推断)`), so answers come through in the language the assistant replied in.

---

## Private by design

- **Local first.** Everything — memories, imports, mapping, audit — lives on the user’s machine. No account, no cloud, no telemetry.
- **The user chooses every memory.** Nothing is added silently. Inferred facts are confirmed, sensitive facts are flagged, private facts stay on-device.
- **Secrets are removed before review.** Passwords, tokens, private keys, payment cards and government IDs are redacted before a reply is shown or stored.
- **No private memory for agents.** MCP tokens are read-only, bound to one import, hashed at rest and revocable. Private items are never served.
- **Optional AI, explicit only.** Polish a handoff with the user’s own OpenAI-compatible endpoint when they ask for it; the result is reviewed by the user, saved only if they choose, and audited. Off by default.

---

## Quick start

```powershell
git clone https://github.com/michaelatamuk/portmemo.git
cd portmemo
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\portmemo.exe serve
```

Open **http://127.0.0.1:8765**. The first run opens DigitalMate with a fictional sample profile already in place, so you can explore **Import**, **Memory**, **History** and the **Service** console immediately.

**Run your own import:** open **Import**, choose the assistant you have been using, copy the message, paste it there, bring the answer back, review the memories and tap **Add to DigitalMate**.

**Try the service console:** the **Service** tab opens the engine room — MCP access for agents, import sessions with handoff packs and exports, audit, encrypted backup/restore and the optional AI endpoint.

Environment: `PORTMEMO_HOME` (default `~/.portmemo`), `PORTMEMO_HOST` (default `127.0.0.1`), `PORTMEMO_PORT` (default `8765`), `PORTMEMO_AI_API_KEY` for the optional AI endpoint. Remote deployment behind Caddy + Cloudflare Tunnel is documented in [deploy/cloudflared.md](deploy/cloudflared.md).

---

## Develop

```powershell
# Python: service, API, MCP, CLI
.\.venv\Scripts\python.exe -m ruff check src tests
.\.venv\Scripts\python.exe -m mypy
.\.venv\Scripts\python.exe -m pytest -q --cov=portmemo --cov-report=term-missing   # coverage gate 67%
.\.venv\Scripts\lint-imports.exe

# Web: React 19 + TypeScript + Vite PWA
cd web
npm.cmd ci
npm.cmd run dev        # http://localhost:5173 (proxies /api to 127.0.0.1:8765)
npm.cmd run typecheck
npm.cmd run test       # Vitest + Testing Library
npm.cmd run build      # writes ../src/portmemo/api/static/dist
npm.cmd run e2e        # Playwright: import flow, memory, history, service console, offline draft
```

The E2E suite writes the README screenshots into `docs/images/`. CI runs the Python checks on Ubuntu and Windows, the web job (typecheck, Vitest, build drift, Playwright Chromium, screenshot artifact) and a secret scan.

**Project layout**

```text
src/portmemo/core/          extraction, secrets, policy, pack composer, crypto
src/portmemo/store/         plain-file transactions, journal recovery, SQLite index
src/portmemo/connectors/    DigitalMate + jiuwenswarm adapters and memory mapping
src/portmemo/application/   imports, handoffs, tokens, backup, AI polish, MCP service
src/portmemo/api/           FastAPI service + built React PWA
src/portmemo/interfaces/    CLI + MCP (streamable HTTP + stdio)
web/                        React 19 + TypeScript + Vite PWA, Playwright E2E
prompts/                    migration messages for every supported assistant (EN + ZH)
docs/                       architecture, decisions, integrations, screenshots
```

---

## License & credits

MIT © Portmemo contributors. BeeBou artwork is used from the DigitalMate Web project (Apache-2.0); see [CREDITS.md](CREDITS.md).
