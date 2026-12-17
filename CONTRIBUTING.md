# Contributing

Thanks for helping Portmemo. The product is intentionally small: **a local context-transfer wizard between AI assistants, not a memory vault.** Please keep changes inside that scope.

## Ground rules

- Plain files are the source of truth; SQLite is disposable. Every mutation goes through the workspace transaction coordinator.
- Imported text and agent input are data, never instructions. No new MCP write/delete/config tools; tokens stay read-only and transfer-bound.
- `private` is never eligible in work handoffs or MCP; `sensitive` is never auto-selected; private personal inclusion requires preview confirmation.
- No telemetry, accounts, cloud dependency or phone-home. Optional AI endpoint stays off by default.
- New connectors adapters must be pure transformations or an explicit, bounded local write with a backup. Do not modify third-party assistants from this repo.

## Development setup

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
$env:PYTHONPATH=''
.\.venv\Scripts\portmemo.exe serve --port 8765
```

Run the checks before opening a PR:

```powershell
$env:PYTHONPATH=''
.\.venv\Scripts\python.exe -m ruff check src tests
.\.venv\Scripts\python.exe -m mypy
.\.venv\Scripts\python.exe -m pytest -q --cov=portmemo --cov-report=term-missing
.\.venv\Scripts\lint-imports.exe

cd web
npm.cmd ci
npm.cmd run typecheck
npm.cmd run test
npm.cmd run build              # rebuild the committed bundle in src/portmemo/api/static/dist
npm.cmd run e2e                # Playwright; starts its own server on 127.0.0.1:8787
```

On Linux/macOS use `lint-imports`; `mypy` must be clean on both Linux and Windows (the CI matrix
checks both). The coverage gate is 67% (branch coverage, excluding the built static bundle).
Playwright uses system Edge on Windows locally (`msedge`) and Chromium in CI; screenshots written by
the E2E suite land in `docs/images/`. Commit the rebuilt bundle whenever `web/` changes — CI checks
it for drift.

### AI endpoint safety

The optional AI endpoint is off by default. Any AI-assisted action must be an explicit human click,
must not include private items, must not write to transfers/items/settings automatically, and must
audit metadata only (no prompt/response content). Tests use `httpx.MockTransport`; never call a real
model in CI.

## Where things go

| Change | Place |
|---|---|
| Pure rules, parser, secret guard, pack policy/composer, crypto | `src/portmemo/core/` |
| Paths, front matter/codec, atomic files, coordinator/journal, SQLite index | `src/portmemo/store/` |
| Use cases (transfers, tokens, backup, export, MCP service, onboarding) | `src/portmemo/application/` |
| Source/destination adapters (DigitalMate, jiuwenswarm, future Chinese sources) | `src/portmemo/connectors/` |
| FastAPI app, security middleware, routes, bundled UI | `src/portmemo/api/` |
| CLI and MCP adapter | `src/portmemo/interfaces/` |
| Prompt kits (runtime constants in `core/prompts.py` + mirrored files) | `prompts/` |
| Architecture decisions | `docs/decisions/` |

Keep modules named by responsibility; no junk-drawer `utils`/`common` packages. Tests live in `tests/` and use temporary homes; never use real vault data.

## Security and secrets

- Do not open public issues for exploitable vulnerabilities; use GitHub's Security tab.
- Never commit tokens, local vaults, `.env`, backup passwords or private assistant workspaces.
- MCP tokens are shown once; store only hashes. `PORTMEMO_AI_API_KEY` and `PORTMEMO_AUTH_TOKEN` are environment-only.

## Commits and PRs

- Conventional commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`), one coherent slice per PR.
- Update tests and docs in the same change. CI must be green on Ubuntu and Windows.
- By contributing you agree your work is licensed under the MIT License.
