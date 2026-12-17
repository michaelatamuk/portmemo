<div align="center">
  <img src="docs/images/hero.png" alt="Portmemo — import memory from any AI assistant into DigitalMate" width="100%">
</div>

<h1 align="center">Portmemo</h1>

<p align="center">
  <strong>Import memory from any assistant into DigitalMate.</strong><br>
  Bring what Kimi, Doubao, Qwen, DeepSeek, ChatGPT, Claude and other assistants know about you —
  review it, keep what matters and add it to DigitalMate.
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

**Portmemo imports memory from any AI assistant into DigitalMate.**

Pick the assistant you have been talking to, copy its migration message, bring the answer back and choose what to keep. The selected memories land in DigitalMate’s own “About you” memory sheet — arranged into the sections DigitalMate uses every day. Memory flows one way: from another assistant into DigitalMate.

- **Any assistant** — Kimi, Doubao, Qwen, DeepSeek, Yuanbao, Wenxiaoyan, Xiaoyi, Zhipu Qingyan, iFlytek Spark, MiniMax, ChatGPT, OpenAI Dots, Claude, Claude Duet, Gemini, Gemini Minis, Meta Muse, Copilot, Grok, Grok Bot, Perplexity and Mistral Le Chat.
- **You choose every memory** — edit, keep or drop each card. Inferred facts ask for confirmation, secrets are removed before review and private facts stay on-device.
- **DigitalMate memory, in its place** — Background, Communication style, Interests and preferences, Current focus, People, Boundaries and do-not-say, Tools and environment, Health and dietary, Other things to remember, and Private — only you.
- **Local-first** — imports, history, audit and backups live on this device. No account, cloud or telemetry.
- **Built to embed** — a REST API, a read-only MCP endpoint for agents and encrypted backups sit behind the DigitalMate experience.

<details>
<summary><strong>All tools</strong> — the full list, grouped</summary>

**📥 Import**
- **Source picker** — 22 assistants, Chinese assistants first.
- **Prompt kit** — copy the tailored English or Chinese migration message and open the assistant in one click.
- **Reply composer** — paste the answer or press **Paste** to read the clipboard, then tap **Read my memory**.
- **Review cards** — edit, keep or drop every memory; **Select all ready** / **Select none**; adjust subject, scope and privacy; inferred, sensitive, private and **secret removed** badges.
- **Live DigitalMate preview** — see which sections will hold the selected memories before adding them.
- **Add to DigitalMate** — confirmation with the populated memory sheet, **View DigitalMate memory** and **Import from another assistant**.

**🧠 Memory**
- **What DigitalMate remembers** — name, headline, personality pill, tags, summary and sections populated from the real import.
- **Sections** — Background, Communication style, Interests and preferences, Current focus, People, Boundaries and do-not-say, Tools and environment, Health and dietary, Other things to remember, and Private — only you.
- **Multiple imports** — switch between sources; each section keeps its import source and timestamp.

**🕘 History**
- **Every import** — shown as “Assistant → DigitalMate” with memory count, date and source.
- **Open or remove** — **View memory**, **Remove**, or **Clear all imported memory**.

**🛠️ Service**
- **MCP access** — scoped, read-only tokens bound to one import; agents call `get_context` and `search_items`; revoke any time.
- **Import sessions** — inspect an import, rebuild handoff packs with a token budget, preview Markdown, export DigitalMate / jiuwenswarm artifacts and optionally **Polish with AI**.
- **Audit, backup & settings** — hash-chained audit log, encrypted backup and restore, data export, AI endpoint test and local settings.

**💡 Good to know**
- **First run** — a fictional sample profile (Maya Chen) is already in place so every tab can be explored immediately.
- **Real import** — `GET /api/transfers/{id}/integrate/digitalmate` returns the populated `MemoryProfile` with per-section traceability.
- **Private stays private** — private memories sit in their own section and are never served to MCP agents.
- **Offline shell** — the installable PWA opens offline and keeps your draft; reconnect to parse or add memories.
- **Optional AI** — core import flows never call a model; **Polish with AI** runs only when configured and requested.

</details>

---

## A look inside

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <img src="docs/images/import.png" alt="Import memory into DigitalMate — source picker with Chinese assistants first">
    </td>
    <td width="50%" align="center" valign="top">
      <img src="docs/images/review.png" alt="Choose what DigitalMate remembers — editable memory cards and live preview">
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top"><sub><strong>Import</strong> — pick a source, copy the prompt, paste the reply.</sub></td>
    <td width="50%" align="center" valign="top"><sub><strong>Review</strong> — edit, keep or drop each memory; secrets are already removed.</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <img src="docs/images/done.png" alt="Memory imported — populated DigitalMate memory profile">
    </td>
    <td width="50%" align="center" valign="top">
      <img src="docs/images/memory.png" alt="What DigitalMate remembers — populated memory sheet">
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top"><sub><strong>Done</strong> — the populated memory profile, ready to view.</sub></td>
    <td width="50%" align="center" valign="top"><sub><strong>Memory</strong> — what DigitalMate remembers.</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/images/history.png" width="300" alt="Import history with View memory and Remove actions">
</p>
<p align="center"><sub><strong>History</strong> — view or remove any import.</sub></p>

<sub>Captured from the fictional sample profile (Maya Chen).</sub>

---

## How it works

1. **Pick a source** — choose the assistant you have been talking to and copy its migration message.
2. **Bring the reply** — paste the answer and tap **Read my memory**.
3. **Review** — edit, keep or drop cards. Secrets are already removed; inferred facts ask for confirmation.
4. **Add to DigitalMate** — memories fill DigitalMate’s `MemoryProfile` sections and stay in **History**.

### Small details that matter

- **Languages:** English and Chinese prompts, section headings and inferred markers (`(inferred)` / `(推断)`).
- **Secret removal:** passwords, tokens, private keys, payment cards and government IDs are redacted before a reply is shown or stored.
- **DigitalMate shape:** `name`, `headline`, `summary`, `tags`, `mbti`, `sections[]`; every section is traceable to the item it came from.
- **Handoffs and exports:** Markdown handoff packs, DigitalMate profile JSON and first-message Markdown, and jiuwenswarm `USER.md` append with automatic backup in the Service console.
- **Agents:** read-only MCP tokens bound to one import, hashed at rest and revocable; private memories are never served. MCP runs over streamable HTTP at `/mcp` and over stdio with `portmemo mcp`.
- **Backups:** password-encrypted backup and restore, JSON or readable Markdown export of all imports, and a disposable SQLite index rebuilt from local files.
- **Offline:** the service worker precaches the app shell and assets only — never `/api` or `/mcp` — and the current import draft stays in local storage.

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

Open **http://127.0.0.1:8765**. The first run opens directly inside DigitalMate with a fictional sample profile already in place.

- **Import your memory:** **Import** → pick an assistant → copy the prompt → paste the reply → review → **Add to DigitalMate**.
- **Service console:** **Service** → MCP access, import sessions, audit, encrypted backups and the optional AI endpoint.
- **Start clean:** **History** → **Clear all imported memory**.
- **Remote deployment:** see [`deploy/cloudflared.md`](deploy/cloudflared.md).

> **Before your first step:** everything is stored in the local workspace (`PORTMEMO_HOME`, default `~/.portmemo`). The sample profile is fictional; real imports are parsed and saved only on this machine.

---

## Pick how to bring memory in

- **Assistant message — universal.** Pick an assistant, copy the tailored migration message, paste it there, bring the answer back into Portmemo. **Speed:** a few minutes. **You need:** access to that assistant.
- **REST API — embedded.** Assistants call `POST /api/transfers` and `GET /api/transfers/{id}/integrate/digitalmate` to map reviewed memories into DigitalMate. **Speed:** instant. **You need:** the local Portmemo service.
- **MCP — agents.** Create a scoped, read-only token in **Service → MCP access**; agents call `get_context` and `search_items`. **Speed:** instant. **You need:** the local Portmemo service.

<details>
<summary><strong>Which should I choose?</strong></summary>

- **Coming from a cloud assistant like Kimi, ChatGPT, Claude or Gemini?** Use the assistant message — it needs nothing but the chat you already have.
- **Building an assistant or onboarding flow?** Embed the REST API and call the DigitalMate mapping endpoint after the user confirms their memories.
- **Connecting a coding agent?** Create a read-only MCP token from **Service → MCP access**.

</details>

<details>
<summary><strong>All supported sources</strong> — Chinese assistants first</summary>

| Source | How Portmemo brings the memory in |
|---|---|
| **Kimi** | Chinese Memory Space message → paste reply |
| **Doubao** | Chinese migration message (豆包记忆) → paste reply |
| **Qwen** | Chinese migration message (千问记忆) → paste reply |
| **DeepSeek** | Chinese migration message → paste reply |
| **Yuanbao** | Chinese migration message (元宝) → paste reply |
| **Wenxiaoyan** | Chinese migration message (文心/文小言) → paste reply |
| **Xiaoyi** | Chinese migration message (小艺) → paste reply |
| **Zhipu Qingyan** | Chinese migration message (智谱清言/GLM) → paste reply |
| **iFlytek Spark** | Chinese migration message (讯飞星火) → paste reply |
| **MiniMax** | Chinese migration message (海螺 AI) → paste reply |
| **ChatGPT** | Ready-to-send migration message → paste reply |
| **OpenAI Dots** | Dot notes + ChatGPT memory migration message → paste reply |
| **Claude** | Project-aware migration message → paste reply |
| **Claude Duet** | Proactive-agent context + Projects migration message → paste reply |
| **Gemini** | Personal-context migration message → paste reply |
| **Gemini Minis** | Mini routines + personal-context migration message → paste reply |
| **Meta Muse** | Muse-tailored migration message → paste reply |
| **Copilot** | Copilot-tailored migration message → paste reply |
| **Grok** | Memories-aware migration message → paste reply |
| **Grok Bot** | Named Bot context + Memories migration message → paste reply |
| **Perplexity** | Memory & Spaces migration message → paste reply |
| **Mistral Le Chat** | Memories-aware migration message → paste reply |

</details>

---

## How it is built

One local FastAPI service on port `8765` serves the REST API, the MCP endpoint and the bundled React 19 PWA. Imports, audit and backups live in `PORTMEMO_HOME` (default `~/.portmemo`); a disposable SQLite index can be rebuilt at any time. The PWA is an installable offline shell; prompts and status are cached for offline use, and the current import draft stays in local storage.

<details>
<summary><strong>Developer reference: project files</strong></summary>

```text
src/portmemo/core/          extraction, secrets, policy, pack composer, crypto
src/portmemo/store/         plain-file transactions, journal recovery, SQLite index
src/portmemo/connectors/    DigitalMate destination adapter + assistant formats
src/portmemo/application/   imports, handoffs, tokens, backup, AI polish, MCP service
src/portmemo/api/           FastAPI service + built React PWA
src/portmemo/interfaces/    CLI + MCP (streamable HTTP + stdio)
web/                        React 19 + TypeScript + Vite PWA, Playwright E2E
prompts/                    migration messages for every supported assistant (EN + ZH)
docs/                       architecture, decisions, integrations, screenshots
```

</details>

<details>
<summary><strong>Developer reference: API groups and environment</strong></summary>

- **Imports and parsing:** `POST /api/transfers/parse`, `GET /api/prompts`, `GET/POST/DELETE /api/transfers`, `GET/PATCH/DELETE /api/transfers/{id}`.
- **DigitalMate mapping:** `GET /api/transfers/{id}/integrate/digitalmate` returns the populated `MemoryProfile` and section traceability.
- **Handoffs and exports:** `POST /api/transfers/{id}/handoffs`, `/preview`, `/download`, `/export/{target}` and `/ai-polish`.
- **Agents and MCP:** `GET/POST /api/tokens`, `DELETE /api/tokens/{token_id}`, MCP at `/mcp` and `portmemo mcp` (stdio).
- **Operations:** `/api/status`, `/api/health`, `/api/settings`, `/api/audit`, `/api/export`, `/api/import`, `/api/backup/encrypted`, `/api/restore/encrypted`, `/api/reindex`, `/api/onboarding`.

| Environment variable | Default | Purpose |
|---|---|---|
| `PORTMEMO_HOME` | `~/.portmemo` | Local workspace: imports, audit, backups and index |
| `PORTMEMO_HOST` / `PORTMEMO_PORT` | `127.0.0.1` / `8765` | Where the local service listens |
| `PORTMEMO_AUTH_TOKEN` | — | Bearer auth for API and remote/LAN binding |
| `PORTMEMO_ALLOWED_HOSTS` | — | Explicit Host allowlist for remote/LAN binding |
| `PORTMEMO_ALLOWED_ORIGINS` | — | Extra browser origins allowed for writes |
| `PORTMEMO_TLS_TERMINATED` | — | Set to `1` when TLS terminates in front |
| `PORTMEMO_AI_API_KEY` | — | Key for optional **Polish with AI** |

CLI: `portmemo serve`, `init`, `status`, `import`, `handoff`, `export`, `backup-cmd`, `restore`, `doctor`, `reindex`, `mcp`.

Technical console screenshot: [`docs/images/service.png`](docs/images/service.png).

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
npm.cmd run dev        # http://localhost:5173
npm.cmd run typecheck
npm.cmd run test       # Vitest
npm.cmd run build      # writes ../src/portmemo/api/static/dist
npm.cmd run e2e        # Playwright; also writes docs/images screenshots
```

The Playwright suite covers sample boot, Memory/History/Service, a trusted-click ChatGPT import with secret and inferred checks, live preview, Add to DigitalMate, history removal, service console MCP token + AI polish gating and the offline PWA draft.

## License

MIT — see [`LICENSE`](LICENSE). BeeBou artwork is from the DigitalMate Web project (Apache-2.0); see [`CREDITS.md`](CREDITS.md).

---

<div align="center">
  <sub>Built with <a href="https://fastapi.tiangolo.com/">FastAPI</a> and <a href="https://react.dev/">React 19</a> · Bundled as an installable PWA</sub><br>
  <sub>BeeBou artwork from DigitalMate Web (Apache-2.0) · MIT License</sub>
</div>
