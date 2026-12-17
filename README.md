<div align="center">
  <img src="docs/images/hero.png" alt="Portmemo — import memory from any AI assistant into DigitalMate" width="100%">
</div>

<h1 align="center">Portmemo</h1>

<p align="center">
  <strong>Import memory from any assistant into DigitalMate.</strong><br>
  Bring what another AI knows about you — review it, keep what matters, add it to DigitalMate.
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

- **Any assistant** — ChatGPT, Claude, Gemini, Meta Muse, Copilot, Kimi, Doubao, Qwen, Yuanbao, Wenxiaoyan, Xiaoyi, jiuwenswarm and DigitalMate.
- **You choose** — edit, keep or drop every memory. Secrets are removed before review; private facts stay on-device.
- **Local** — everything stays on this device. No account, cloud or telemetry.

<details>
<summary><strong>All tools</strong></summary>

- **Import** — source picker, prompt + open, paste reply, review cards, live DigitalMate preview, **Add to DigitalMate**.
- **Memory** — DigitalMate’s “About you” sheet, filled from the real import.
- **History** — **View memory**, **Remove**, **Clear all imported memory**.
- **Service** — MCP tokens, handoff packs and exports, audit, encrypted backup, optional **Polish with AI**.

</details>

---

## A look inside

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <img src="docs/images/import.png" alt="Import memory into DigitalMate — source picker">
    </td>
    <td width="50%" align="center" valign="top">
      <img src="docs/images/review.png" alt="Review memories — editable cards and live preview">
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top"><sub><strong>Import</strong> — pick a source, copy the prompt, paste the reply.</sub></td>
    <td width="50%" align="center" valign="top"><sub><strong>Review</strong> — edit, keep or drop each memory.</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <img src="docs/images/done.png" alt="Memory imported">
    </td>
    <td width="50%" align="center" valign="top">
      <img src="docs/images/memory.png" alt="What DigitalMate remembers">
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top"><sub><strong>Done</strong> — populated memory profile.</sub></td>
    <td width="50%" align="center" valign="top"><sub><strong>Memory</strong> — what DigitalMate remembers.</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/images/history.png" width="300" alt="Import history">
</p>
<p align="center"><sub><strong>History</strong> — view or remove any import.</sub></p>

<p align="center">
  <img src="docs/images/service.png" alt="Portmemo Service">
</p>
<p align="center"><sub><strong>Service</strong> — MCP, handoffs, audit and backups.</sub></p>

<sub>Captured from the fictional sample profile (Maya Chen).</sub>

---

## How it works

1. **Pick a source** — copy its migration message, or load DigitalMate/jiuwenswarm directly.
2. **Paste the reply** — tap **Read my memory**.
3. **Review** — edit, keep or drop cards. Secrets are already removed.
4. **Add to DigitalMate** — memories fill DigitalMate’s memory sections and stay in **History**.

English and Chinese prompts are supported; private memories are never exposed to MCP agents.

---

## Run it in a minute

**You need:** Python 3.12 or 3.13. Node.js is only for frontend development.

```powershell
git clone https://github.com/michaelatamuk/portmemo.git
cd portmemo
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\portmemo.exe serve
```

On macOS/Linux: `python3 -m venv .venv`, `source .venv/bin/activate`, `python -m pip install -e .`, `portmemo serve`.

Open **http://127.0.0.1:8765**. A fictional sample profile is already in place.

- **Import your memory:** **Import** → pick an assistant → copy the prompt → paste the reply → review → **Add to DigitalMate**.
- **Service console:** **Service** → MCP, import sessions, audit, backups, AI endpoint.
- **Start clean:** **History** → **Clear all imported memory**.
- **Remote:** see [`deploy/cloudflared.md`](deploy/cloudflared.md).

---

## Sources

| Source | How it works |
|---|---|
| **ChatGPT, Claude, Gemini, Meta Muse, Copilot, Kimi, Doubao, Qwen, Yuanbao, Wenxiaoyan, Xiaoyi** | Copy the migration message → paste the reply |
| **DigitalMate** | Paste profile JSON or DigitalMate Web backup |
| **jiuwenswarm** | Load local `USER.md`, project `MEMORY.md` and daily notes |
| **Embedded / agents** | `POST /api/transfers` + `GET /api/transfers/{id}/integrate/digitalmate`; MCP at `/mcp` |

---

## How it is built

One local FastAPI service serves the API, MCP endpoint and React 19 PWA. Data lives in `PORTMEMO_HOME` (default `~/.portmemo`).

<details>
<summary><strong>Project files</strong></summary>

```text
src/portmemo/core/          extraction, secrets, policy, crypto
src/portmemo/store/         local files + disposable SQLite index
src/portmemo/connectors/    DigitalMate + jiuwenswarm adapters and memory mapping
src/portmemo/application/   imports, handoffs, tokens, backup, AI polish, MCP
src/portmemo/api/           FastAPI service + built React PWA
src/portmemo/interfaces/    CLI + MCP (HTTP + stdio)
web/                        React 19, TypeScript, Vite PWA, Playwright
prompts/                    migration messages (EN + ZH)
docs/                       architecture, integrations, screenshots
```

</details>

<details>
<summary><strong>API and environment</strong></summary>

- **Imports:** `POST /api/transfers/parse`, `GET /api/prompts`, `GET /api/connectors/jiuwenswarm/read`, `/api/transfers`.
- **DigitalMate:** `GET /api/transfers/{id}/integrate/digitalmate`.
- **Handoffs:** `POST /api/transfers/{id}/handoffs`, `/preview`, `/download`, `/export/{target}`, `/deliver/jiuwenswarm`, `/ai-polish`.
- **Agents:** `/api/tokens`, MCP at `/mcp` and `portmemo mcp`.
- **Ops:** `/api/status`, `/api/health`, `/api/settings`, `/api/audit`, `/api/export`, `/api/import`, `/api/backup/encrypted`, `/api/restore/encrypted`, `/api/reindex`, `/api/onboarding`.

| Env | Default | Purpose |
|---|---|---|
| `PORTMEMO_HOME` | `~/.portmemo` | Workspace directory |
| `PORTMEMO_HOST` / `PORTMEMO_PORT` | `127.0.0.1` / `8765` | Listen address |
| `PORTMEMO_AUTH_TOKEN` | — | Bearer auth for remote/LAN binding |
| `PORTMEMO_ALLOWED_HOSTS` | — | Host allowlist |
| `PORTMEMO_TLS_TERMINATED` | — | Set to `1` behind TLS |
| `PORTMEMO_AI_API_KEY` | — | Key for **Polish with AI** |
| `PORTMEMO_JIUWENSWARM_HOME` | `~/.jiuwenswarm` | jiuwenswarm workspace |

CLI: `portmemo serve`, `init`, `status`, `import`, `handoff`, `export`, `backup-cmd`, `restore`, `doctor`, `reindex`, `mcp`.

</details>

```powershell
# Python
.\.venv\Scripts\python.exe -m ruff check src tests
.\.venv\Scripts\python.exe -m mypy
.\.venv\Scripts\python.exe -m pytest -q --cov=portmemo --cov-report=term-missing   # gate 67%
.\.venv\Scripts\lint-imports.exe

# Web
cd web
npm.cmd ci
npm.cmd run typecheck
npm.cmd run test
npm.cmd run build
npm.cmd run e2e        # also writes docs/images screenshots
```

## License

MIT — see [`LICENSE`](LICENSE). BeeBou artwork is from DigitalMate Web (Apache-2.0); see [`CREDITS.md`](CREDITS.md).

---

<div align="center">
  <sub>FastAPI + React 19 PWA · BeeBou from DigitalMate Web (Apache-2.0) · MIT</sub>
</div>
