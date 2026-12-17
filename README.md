<div align="center">
  <img src="docs/images/hero.png" alt="Portmemo — memory import for AI assistants: bring memory from ChatGPT, Claude, Gemini, Kimi and more into DigitalMate" width="100%">
</div>

<h1 align="center">Portmemo</h1>

<p align="center">
  <strong>Your new assistant should know you on day one.</strong><br>
  Portmemo brings a user’s memory from ChatGPT, Claude, Gemini, Kimi, Doubao and other
  assistants into the one they are starting with. Review every memory, keep what matters,
  and watch it settle into DigitalMate’s own memory sheet.
</p>

<p align="center">
  <a href="https://github.com/michaelatamuk/portmemo/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/michaelatamuk/portmemo/actions/workflows/ci.yml/badge.svg?style=flat-square"></a>
  <img alt="Python 3.12+" src="https://img.shields.io/badge/Python-3.12%2B-181B23?style=flat-square&logo=python&logoColor=E9C46A">
  <img alt="FastAPI local" src="https://img.shields.io/badge/FastAPI-local-181B23?style=flat-square&logo=fastapi&logoColor=2A9D8F">
  <img alt="React 19 PWA" src="https://img.shields.io/badge/React_19-PWA-181B23?style=flat-square&logo=react&logoColor=61DAFB">
  <img alt="MCP ready" src="https://img.shields.io/badge/MCP-ready-181B23?style=flat-square&labelColor=E76F51">
  <img alt="Local-first" src="https://img.shields.io/badge/Local--first-181B23?style=flat-square&logo=sqlite&logoColor=2A9D8F">
  <img alt="License MIT" src="https://img.shields.io/badge/License-MIT-181B23?style=flat-square&logo=opensourceinitiative&logoColor=2A9D8F">
</p>

---

## What Portmemo is

Portmemo is the memory import layer for AI assistants. A user picks the assistant they have been talking to, asks it for a memory snapshot in one click, brings the answer back, and reviews it as simple memory cards. Selected memories are mapped into the memory model of the assistant they are moving to.

The first integration is **DigitalMate**, and the bundled web app is a working DigitalMate surface: a phone-style app with BeeBou, **Import**, **Memory**, **History** and a separate **Service** console. Every import is real — the stored snapshot, the chosen memories and the DigitalMate memory sheet all come from the actual reply.

- **One flow, every assistant.** Tailored migration messages for 11 cloud assistants, direct import from DigitalMate JSON/backups, and direct reading of a local jiuwenswarm workspace.
- **You approve every memory.** Edit, keep or drop each card before it lands. Inferred facts ask for confirmation, sensitive facts are flagged, private facts stay on-device, and likely secrets are removed before review.
- **DigitalMate memory, in its place.** Selected memories fill the same `MemoryProfile` and sections DigitalMate uses — Background, Communication style, Interests and preferences, Current focus, People, Boundaries and do-not-say, Tools and environment, Health and dietary, Other things to remember, and Private — only you.
- **Memory you can see and manage.** **Memory** shows “What DigitalMate remembers”; **History** keeps every import with **View memory** and **Remove**.
- **Local-first data.** Imports, memory mapping, audit log and backups live in the local Portmemo workspace. No account, cloud or telemetry is required, and the PWA shell and your draft survive an offline reload.
- **Built to embed and connect.** A REST API, a read-only MCP endpoint for agents, encrypted backups and a separate **Service** console sit behind the DigitalMate experience.

<details>
<summary><strong>All memory tools</strong> — the full list, grouped</summary>

**📥 Import**
- **Source picker** — ChatGPT, Claude, Gemini, Meta Muse, Copilot, Kimi, Doubao, Qwen, Yuanbao, Wenxiaoyan, Xiaoyi, jiuwenswarm and DigitalMate.
- **Prompt kit** — Copy the tailored English or Chinese migration message and open the assistant in one click.
- **Reply composer** — Paste the answer (or press **Paste** to read the clipboard), then tap **Read my memory**.
- **Direct sources** — Load a local jiuwenswarm workspace (`USER.md`, project `MEMORY.md`, daily notes) or paste a DigitalMate profile JSON / DigitalMate Web backup.
- **Review cards** — Edit, keep or drop every memory; **Select all ready** and **Select none**; adjust subject, scope and privacy; inferred, sensitive, private and **secret removed** badges.
- **Live DigitalMate preview** — See which sections will hold the selected memories before adding them.
- **Add to DigitalMate** — Confirmation sheet with the populated memory profile, **View DigitalMate memory** and **Import from another assistant**.

**🧠 Memory**
- **What DigitalMate remembers** — Name, headline, personality pill, tags, summary and sections populated from the real import.
- **Sections** — Background, Communication style, Interests and preferences, Current focus, People, Boundaries and do-not-say, Tools and environment, Health and dietary, Other things to remember, and Private — only you.
- **Multiple imports** — Switch between imports by source; each section keeps its source label and import timestamp.

**🕘 History**
- **Every import** — Shown as “Assistant → DigitalMate” with memory count, date and source.
- **Open or remove** — **View memory** or **Remove** an import; **Clear all imported memory** resets the workspace.

**🛠️ Service console**
- **MCP access** — Create scoped, read-only tokens bound to one import; agents call `get_context` and `search_items`; revoke a token at any time.
- **Import sessions** — Inspect an import, rebuild handoff packs with a token budget, preview Markdown, export DigitalMate / jiuwenswarm artifacts and optionally **Polish with AI**.
- **Audit, backup & settings** — Hash-chained audit log, encrypted backup and restore, data export, AI endpoint test and local settings.

**💡 Good to know**
- **First run** — A fictional sample profile (Maya Chen) is already in place so Import, Memory, History and Service can be explored right away.
- **Real import, verifiable mapping** — Choose memories, tap **Add to DigitalMate**, and `GET /api/transfers/{id}/integrate/digitalmate` returns the populated profile with per-section traceability.
- **Private stays private** — Private memories sit in their own section, stay on this device and are never returned to MCP agents.
- **Offline shell** — The installable PWA opens offline with its last cached shell and keeps your draft; reconnect to parse or add memories.
- **Optional AI** — Core import flows never call a model. AI polish runs only when configured and requested; every result is reviewed and saved only if you choose.
</details>

---

## A look inside

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <img src="docs/images/import.png" alt="Bring your memory to DigitalMate — source picker with ChatGPT, Claude, Gemini, Meta Muse, Copilot, Kimi, Doubao, Qwen, Yuanbao, Wenxiaoyan, Xiaoyi and jiuwenswarm">
    </td>
    <td width="50%" align="center" valign="top">
      <img src="docs/images/review.png" alt="Choose what DigitalMate remembers — editable memory cards, secret removed banner, inferred and sensitive markers and live DigitalMate preview">
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top"><sub><strong>Import inside DigitalMate</strong> — choose where you have been talking, copy the tailored message and paste the reply in the chat-style composer.</sub></td>
    <td width="50%" align="center" valign="top"><sub><strong>Choose what DigitalMate remembers</strong> — every card is yours to edit, keep or drop; secrets are removed before you see them and the live preview shows the destination sections.</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <img src="docs/images/done.png" alt="You're all set — DigitalMate now remembers imported memories, arranged into sections">
    </td>
    <td width="50%" align="center" valign="top">
      <img src="docs/images/memory.png" alt="What DigitalMate remembers — populated About you memory profile with name, headline, tags, summary and sections including Private — only you">
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top"><sub><strong>All set</strong> — the populated memory profile appears right on the confirmation screen with a direct link to **View DigitalMate memory**.</sub></td>
    <td width="50%" align="center" valign="top"><sub><strong>Memory</strong> — DigitalMate’s “About you” memory sheet filled from the real import, including the local-only Private section.</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/images/history.png" width="300" alt="Import history — DigitalMate imports shown as Assistant to DigitalMate with View memory and Remove actions">
</p>
<p align="center"><sub><strong>History</strong> — every import in one place, with **View memory**, **Remove** and **Clear all imported memory**.</sub></p>

<p align="center">
  <img src="docs/images/service.png" alt="Portmemo Service — MCP access, handoffs and exports, audit, backup and AI endpoint cards">
</p>
<p align="center"><sub><strong>Portmemo Service</strong> — the engine room behind DigitalMate: MCP access, import sessions with handoff packs and exports, audit, encrypted backup and the optional AI endpoint.</sub></p>

> Screenshots are real captures from the Playwright E2E run. They start from the built-in fictional sample profile (Maya Chen), so every tab can be explored immediately; your own import goes through the same flow and lands in the same memory sheet.

---

## How it works

Portmemo turns a reply from another assistant — or an existing profile/workspace — into reviewed DigitalMate memory in four stages.

1. **Source** — Pick where you have been talking. Prompt-based assistants get a tailored migration message to copy and open; jiuwenswarm and DigitalMate profiles are read directly.
2. **Reply** — Paste the assistant’s answer in the chat-style composer and tap **Read my memory**. Portmemo parses headings and bullets, marks inferred facts, flags sensitive or private items and strips likely secrets before review.
3. **Review** — Choose what DigitalMate remembers. Every card is editable; inferred items start unchecked for confirmation, private and sensitive items are flagged, and the live preview shows which DigitalMate section each memory will land in.
4. **Memory** — Tap **Add N memories to DigitalMate**. Portmemo saves the import, maps the selected items into DigitalMate’s `MemoryProfile` sections and opens the populated memory sheet. The import stays in **History** for later viewing or removal.

### Small details that matter

- **Languages:** English and Chinese prompts, section headings and inferred markers (`(inferred)` / `(推断)`), so answers come through in the language the assistant replied in.
- **Secret removal:** passwords, tokens, private keys, payment cards and government IDs are redacted before a reply is shown or stored.
- **DigitalMate shape:** `name`, `headline`, `summary`, `tags`, `mbti`, `sections[]` — every section is traceable to the item it came from.
- **Take it with you:** Markdown handoff packs, DigitalMate profile JSON and first-message Markdown, and a one-click jiuwenswarm `USER.md` append with an automatic backup.
- **Agents:** read-only MCP tokens bound to one import, hashed at rest and revocable; private memories are never served. MCP works over streamable HTTP at `/mcp` and over stdio with `portmemo mcp`.
- **Backups and exports:** password-encrypted backup/restore, JSON or readable Markdown export of all imports, and a disposable SQLite index rebuilt from local files.
- **Offline:** the service worker precaches the app shell and assets only — never `/api` or `/mcp` — and the current import draft stays in local storage.
- **Clear states:** offline banner, empty memory state, inline errors, removal confirmations and busy button states.

---

## Run it in a minute

**You need:** Python 3.12 or 3.13. Node.js is only needed for frontend development; the built React PWA ships inside the Python package.

```powershell
git clone https://github.com/michaelatamuk/portmemo.git
cd portmemo
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\portmemo.exe serve
```

On macOS or Linux, create the environment with `python3 -m venv .venv`, activate it with `source .venv/bin/activate`, then run `python -m pip install -e .` and `portmemo serve`.

Open **http://127.0.0.1:8765**. The first run opens directly inside DigitalMate with a fictional sample profile already in place, so every tab works immediately.

- **Run your own import:** open **Import**, choose the assistant you have been using, copy the message, bring the answer back, review the memories and tap **Add to DigitalMate**.
- **Try the Service console:** the **Service** tab opens MCP access, import sessions and handoff packs, audit, encrypted backups and the optional AI endpoint.
- **Start clean:** open **History** and choose **Clear all imported memory** to reset the sample and your imports.
- **Put it on a server:** binding beyond loopback requires `PORTMEMO_AUTH_TOKEN`, `PORTMEMO_ALLOWED_HOSTS` and TLS termination (`PORTMEMO_TLS_TERMINATED=1`) in front. A Caddy + Cloudflare Tunnel setup is documented in [`deploy/cloudflared.md`](deploy/cloudflared.md); `/mcp` bypasses Basic Auth and uses Portmemo Bearer tokens.

> **Before your first step:** Portmemo stores everything in its local workspace (`PORTMEMO_HOME`, default `~/.portmemo`). The sample profile is fictional; real imports are parsed and saved only on this machine.

---

## Pick how to bring memory in

- **Assistant message — universal.** Pick ChatGPT, Claude, Gemini, Meta Muse, Copilot, Kimi, Doubao, Qwen, Yuanbao, Wenxiaoyan or Xiaoyi; copy the tailored migration message, open the assistant, paste it and bring the answer back. **Speed:** a few minutes. **You need:** access to that assistant.
- **DigitalMate JSON — direct.** Choose DigitalMate and paste a `MemoryProfile` JSON or a DigitalMate Web backup; Portmemo reads only the “About you” memory profile. **Speed:** instant. **You need:** an exported profile or backup.
- **jiuwenswarm workspace — direct.** Choose jiuwenswarm and tap **Load from jiuwenswarm**; Portmemo reads `USER.md`, project `MEMORY.md` and daily notes from the local workspace. **Speed:** instant. **You need:** a local jiuwenswarm workspace on this machine.
- **REST API / MCP — embedded.** Assistants call `POST /api/transfers` and `GET /api/transfers/{id}/integrate/digitalmate`; agents read one import through `/mcp` with a scoped token. **Speed:** instant. **You need:** the local Portmemo service.

<details>
<summary><strong>Which should I choose?</strong></summary>

- **Coming from a cloud assistant like ChatGPT, Claude, Gemini or Kimi?** Use the assistant message — it needs nothing but the chat you already have.
- **Already have a DigitalMate profile or backup?** Choose DigitalMate and paste the JSON; no prompt is needed.
- **Use jiuwenswarm on the same computer?** Tap **Load from jiuwenswarm**; Portmemo reads the local memory files for you.
- **Building another assistant or connecting an agent?** Embed the REST API or issue a read-only MCP token from **Service → MCP access**.

</details>

<details>
<summary><strong>All supported sources</strong> — prompt kits and direct readers</summary>

| Source | How Portmemo brings the memory in |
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

</details>

---

## How it is built

Portmemo is a single FastAPI service that serves the REST API, the MCP endpoint and the bundled React 19 PWA on port `8765`. Your workspace lives in a local folder (`PORTMEMO_HOME`, default `~/.portmemo`): plain-file imports and audit records, plus a disposable SQLite index that can be rebuilt at any time. The PWA is an installable offline shell; prompts and status are cached for offline use, and the current import draft stays in local storage. No account, cloud or telemetry is required; the optional AI endpoint is used only for explicit **Polish with AI** requests.

<details>
<summary><strong>Developer reference: project files</strong></summary>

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

</details>

<details>
<summary><strong>Developer reference: API groups, environment and commands</strong></summary>

- **Imports and parsing:** `POST /api/transfers/parse` parses a pasted reply; `GET /api/prompts` returns migration messages; `GET /api/connectors/jiuwenswarm/read` reads the local workspace; `POST /api/transfers` saves a reviewed import; `GET /api/transfers` and `GET/PATCH/DELETE /api/transfers/{id}` list, update and remove imports; `DELETE /api/transfers` clears all imports.
- **DigitalMate mapping:** `GET /api/transfers/{id}/integrate/digitalmate` returns the populated DigitalMate `MemoryProfile` and section traceability (private items stay in their own section).
- **Handoffs and exports:** `POST /api/transfers/{id}/handoffs` builds a pack; `POST /api/transfers/{id}/handoffs/preview` previews it; `GET /api/transfers/{id}/handoffs/{pack_id}/download` and `/export/{target}` export Markdown/JSON/DigitalMate/jiuwenswarm artifacts; `POST /api/transfers/{id}/handoffs/{pack_id}/deliver/jiuwenswarm` appends to local `USER.md` with a backup; `POST /api/transfers/{id}/handoffs/{pack_id}/ai-polish` runs optional AI polish.
- **Agents and MCP:** `GET/POST /api/tokens` and `DELETE /api/tokens/{token_id}` manage scoped read-only tokens; `/mcp` serves streamable HTTP MCP with `get_context` and `search_items`; `portmemo mcp` serves stdio.
- **Operations:** `GET /api/status`, `/api/health`, `/api/settings`, `PATCH /api/settings`, `POST /api/settings/ai/test`, `GET /api/audit`, `GET /api/export`, `POST /api/import`, `POST /api/backup/encrypted`, `POST /api/restore/encrypted`, `POST /api/reindex`, `POST /api/onboarding` and `GET /api/connections/info` cover health, settings, audit, backup/restore and sample setup.

| Environment variable | Default | Purpose |
|---|---|---|
| `PORTMEMO_HOME` | `~/.portmemo` | Local workspace: imports, audit, backups and index |
| `PORTMEMO_HOST` / `PORTMEMO_PORT` | `127.0.0.1` / `8765` | Where the local service listens |
| `PORTMEMO_AUTH_TOKEN` | — | Bearer auth for API and remote/LAN binding (minimum 24 characters) |
| `PORTMEMO_ALLOWED_HOSTS` | — | Explicit Host allowlist for remote/LAN binding |
| `PORTMEMO_ALLOWED_ORIGINS` | — | Extra browser origins allowed for writes |
| `PORTMEMO_TLS_TERMINATED` | — | Set to `1` when TLS terminates in front of Portmemo |
| `PORTMEMO_AI_API_KEY` | — | Key for the optional OpenAI-compatible AI endpoint (**Polish with AI**) |
| `PORTMEMO_JIUWENSWARM_HOME` | `JIUWENSWARM_DATA_DIR` or `~/.jiuwenswarm` | jiuwenswarm workspace to read and append to |
| `PORTMEMO_RATE_LIMIT` | `60` | API requests allowed per minute |
| `PORTMEMO_LOCK_TIMEOUT` | `8` | Seconds to wait for the workspace lock |

CLI commands: `portmemo serve`, `init`, `status`, `import`, `handoff`, `export`, `backup-cmd`, `restore`, `doctor`, `reindex` and `mcp` — run `portmemo --help` for options.

</details>

Run the Python checks:

```powershell
.\.venv\Scripts\python.exe -m ruff check src tests
.\.venv\Scripts\python.exe -m mypy
.\.venv\Scripts\python.exe -m pytest -q --cov=portmemo --cov-report=term-missing   # coverage gate 67%
.\.venv\Scripts\lint-imports.exe
```

Run the web checks:

```powershell
cd web
npm.cmd ci
npm.cmd run dev        # http://localhost:5173 (proxies /api to 127.0.0.1:8765)
npm.cmd run typecheck
npm.cmd run test       # Vitest + Testing Library
npm.cmd run build      # writes ../src/portmemo/api/static/dist
npm.cmd run e2e        # Playwright: import flow, memory, history, service console, offline draft
```

The Playwright suite (`web/e2e/app.spec.ts`) covers sample boot, Memory/History/Service, a trusted-click ChatGPT import with secret and inferred checks, live preview, Add to DigitalMate, history removal, service console MCP token + AI polish gating and the offline PWA draft — and writes the README screenshots into `docs/images/`. CI runs the Python checks on Ubuntu and Windows, the web job (typecheck, Vitest, build drift, Playwright Chromium, screenshot artifact) and a secret scan.

## License

MIT — see [`LICENSE`](LICENSE). BeeBou artwork is used from the DigitalMate Web project (Apache-2.0); see [`CREDITS.md`](CREDITS.md).

---

<div align="center">
  <sub>Built with <a href="https://fastapi.tiangolo.com/">FastAPI</a> and <a href="https://react.dev/">React 19</a> · Bundled as an installable PWA</sub><br>
  <sub>BeeBou artwork from DigitalMate Web (Apache-2.0) · MIT License</sub>
</div>
