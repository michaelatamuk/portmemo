# Project decision sheet — Portmemo v0.1

Following the Agentic App Build Playbook (§1). Filled before product code.

| Question | Answer |
|---|---|
| What job is the user hiring the product to do? | Carry what matters about me from the AI that knows me to the AI I use next, on my terms. |
| Who is the user, and what do they already trust? | Maya, a multi-assistant knowledge worker who trusts plain files and copy-paste more than another vendor's memory; secondarily a developer using MCP-capable coding agents. |
| What are the top three outcomes the product must produce? | (1) A curated vault from a pasted snapshot with a real choice per memory; (2) a budgeted, copyable work or personal context pack that provably excludes private facts; (3) an MCP endpoint plus real audit/forget/export controls. |
| What is irreversible, outbound, costly, or legally sensitive? | Permanent forget; deleting a snapshot with its derived records; including private records in a pack; creating/revoking MCP tokens; restoring a backup over the vault; an explicit optional AI endpoint test. Imported text may contain health, finance or identity data (and accidentally secrets). |
| Which decisions need judgement across ambiguous input? | What to accept, edit, reject or merge; scope/sensitivity/kind of imported bullets; which records fit a purpose; whether an agent proposal is worth keeping. Human-owned. |
| Which decisions have one correct answer and must be deterministic? | Parsing, redaction, schema validation, scope/sensitivity policy, ranking, budget fit, estimation, dedupe scoring, merge mechanics, forget cascade, approval hash checks, auth, rate limits, audit, encryption. |
| What data is sensitive (PII, health, finance, employment, minors)? | All of it potentially: identity, relationships, health/dietary, finances, boundaries, work. Treated as local personal data; private/sensitive classification controls sharing; secrets are never stored. |
| Local-first, single-tenant hosted, or multi-tenant? | Local-first single-user, single-process coordinator (OS lock + journal across server/CLI/stdio). No account, no hosted service. Remote/LAN exposure requires bearer token + allowed hosts + TLS-terminated proxy flag or explicit insecure-LAN acknowledgement; optional Docker for self-hosting. |
| Which runtime and model capability are required? | Python 3.13 + FastAPI + Uvicorn + SQLite + Typer + official MCP SDK; React + TypeScript + Vite PWA. No model required. No embedded autonomous agent runtime: Portmemo uses the openjiuwen playbook's kernel/approval/evidence contracts, not its ReAct runtime, because no agent loop runs inside the product. External agents connect via MCP. |
| What is explicitly out of scope for v0? | Chat UI/model client, notes/KB, scraping or injecting into other assistants, browser extension, native apps, accounts/billing/teams/collab, encrypted multi-device sync, vendor memory runtime, autonomous writes, secret storage, model training, telemetry. |
| What is the definition of done for v0? | Plan approved + critiques recorded; import → curate → work/personal packs → MCP call → forget/export/backup works through the UI/CLI; all deterministic gates in docs/plan.md §11.2 pass; CI green; docs + screenshots + ADRs + privacy/security; public repo and `v0.1.0` tag. |
| What would make us stop or change direction? | See docs/plan.md §15: privacy or trust breach, parser <90%, >5 min to first pack, outbound call by default, wrong-product feedback. |
| What are the three metrics that prove the agent is useful? | Local-only: time to first accepted memory, time to first generated pack (target <5 min), active fact count and packs generated. Agentic honesty: journey coverage via MCP is high for read + propose; default-path ownership by an embedded agent is 0 by design; LLM-generated user-visible output is 0% by default. |

## Agentic / deterministic boundary

| Journey | Default owner | Agent decision | Deterministic tool | Artifact | Human gate |
|---|---|---|---|---|---|
| First run / demo | UI-only | none | onboarding + demo seed | profile | Create portmemo |
| Snapshot import | UI-driven, deterministic | none | parser, secret guard, candidate defaults | source Document + memories | choose/confirm |
| Vault curation | UI-only | none (optional later LLM suggests only) | schema, dedupe scoring, merge mechanics | records | every edit/merge/forget |
| Pack building | deterministic composer | none | policy, ranking, budget, render | saved/printed pack | generate, allow sensitive; private personal only with include + single-use nonce |
| Agent context read | agent-triggered deterministic (MCP) | agent chooses purpose/query | `get_context`, `search_memories`, `list_projects`, `get_profile`, `list_memory_scopes` | ephemeral pack/result + audit | token scope + policy |
| Agent write | agent-triggered proposal (MCP) | agent proposes | `propose_memory`, `propose_forget` | pending Proposal | UI approve/reject with hash |
| Forget / delete snapshot | UI-only | none | cascade/forget kernel | tombstones + audit | typed confirmation / cascade choice |
| Export / backup / restore | UI or CLI | none | export/backup crypto | files | password / explicit action |

## Non-negotiable decisions for v0.1

- Plain files are the source of truth; SQLite is a disposable index rebuilt after every committed mutation.
- Imported and agent-proposed text is data, never instructions or actions.
- `private` is never eligible for work packs or MCP. In personal packs it requires `allow_private` + explicit manual include + a single-use preview confirmation nonce.
- Sensitive records are never auto-selected; manual inclusion requires `allow_sensitive`; MCP read access requires the token's sensitivity grant.
- Agents never write directly; proposals only, approved in the UI with payload hash binding.
- Secret guard (best-effort) redacts/scans at every write boundary; raw tokens, passwords and API keys are never stored or logged.
- Forget purges record, related proposals, index content, and by default snapshot evidence and saved packs containing it; tombstones block revival by import/approval/restore.
- No outbound calls by default; no telemetry; bind `127.0.0.1`.
- One-way layers enforced by import-linter; no junk-drawer modules; one coordinator lock/journal.
