# Portmemo v0.1 — Independent critiques and dispositions

Three independent sub-agent reviews of `docs/plan.md` were run on 2026-12-17 before any product
code was written. Each reviewer read the full plan and project sheet and did not edit files. Their
findings and the resulting plan changes are summarized here; section 17 of `docs/plan.md` maps each
finding to the revision.

## 1. Skeptical product critic

**Verdict:** Reject as written (salvageable; issues 1, 2, 3, 9 disqualifying).

Key findings:
- Default-checking all non-secret candidates contradicts "choose what I remember" and can put
  inferred or health facts in the first pack.
- The plan allowed private records in work packs with `allow_private`, contradicting the
  "provably excludes private facts" promise; sensitive records were auto-included in personal
  packs.
- The five-minute metric started after onboarding and the demo pre-seeded memories; it did not
  measure cold start, real vendor output, reading or review.
- Forget left copies in source snapshots, saved packs, evidence, proposals and index.
- Documented lack of a cross-process concurrency model was a data-integrity hole.
- The parser gate was self-referential and dropped unknown sections.
- Editing a snapshot desynchronized linked memories; "What's included" appeared after save instead
  of before.
- A phone cannot reach `127.0.0.1`; the PWA/mobile promise needed honest remote-access guidance.
- Scope was sequenced with core proof last (MCP, PWA, crypto, CLI all after the UI).
- Optional AI endpoint was pointless scope.
- Metrics/kill criteria were not falsifiable; positioning and launch credibility were asserted.
- MCP grants overlapped confusingly.

Dispositions: all accepted except the optional AI endpoint (kept only because the brief explicitly
requires it, in a narrow inert/guarded form) and the PWA requirement (kept responsive/installable,
with honest HTTPS tunnel/explicit-LAN requirements for phones). Candidate defaults now precheck
only explicit normal bullets; private is banned from work packs; mini user validation (4/5 unaided
under five minutes) is a beta kill criterion; thin-slice-first milestone order adopted; compound
forget adopted; lock/journal coordinator adopted.

## 2. Privacy and security reviewer

**Verdict:** Reject; blockers 1–8.

Key findings (all blocking unless noted):
1. "Secrets are never stored" unattainable; scanning inconsistent across proposals/import/restore/
   settings/errors. → Best-effort wording, scan every write boundary, strip error input, canaries.
2. Forget leaves copies in managed state and SQLite (proposals, merged evidence, packs, snapshots,
   index pages). → Compound default purge, rebuild SQLite, content-free tombstones, honest limits.
3. MCP read tools could return sensitive facts with `allow_sensitive=false`; policy
   contradictions between UI/API/MCP. → One normative matrix + one function; sensitive only with
   `allow_sensitive`; profile normal-only; no existence oracles.
4. Stdio bypassed scopes and raced the server. → Stdio uses same lock/coordinator with explicit
   local principal, read-only + normal sensitivity default, flags to widen; HTTP tokens for scoped.
5. Streamable-HTTP auth/session/revocation underspecified; initial identity cached; SSE outliving
   revocation; separately mounted app bypassing outer middleware. → One outer ASGI stack, bearer on
   every request, per-call revalidation, session/token binding, SSE epoch check, auth-failure
   throttle, M1 spike.
6. LAN bearer over plaintext HTTP. → Non-loopback binding requires token, allowed hosts, and either
   TLS-terminated proxy flag or explicit insecure-LAN acknowledgement; docs recommend HTTPS tunnel.
7. Pack privacy policy contradictions; `allow_private` lacked confirmation; purpose unescaped. →
   Private banned in work/MCP; single-use preview nonce for personal private; metadata escaped.
8. Backup validation/restore unsafe (KDF DoS, zip bombs, path collisions, resurrecting tokens/
   settings/forgotten records, non-atomic). → Exact KDF allowlist, pre-scrypt bounds, gzip/path
   caps, journal-atomic restore, tokens revoked, AI reset, tombstone merge/skip, audit kept.
9. Merge privacy laundering. → Sensitivity = max(inputs), explicit scope, limits enforced.
10. Host/Origin/caching precision. → Parsed exact allowlists, reject `Origin: null`, `no-store` on
    API/MCP/downloads, service worker allowlisted static cache only.
11. Multi-file atomicity, temp permissions, symlink/hardlink. → Coordinator/journal, 0600 temps,
    no symlink following, retries; Windows ACL limit documented.
12. Optional AI endpoint SSRF/egress. → Guarded egress helper, HTTPS/loopback rules, IP checks,
    no redirects/proxy, timeouts/caps, audit metadata only.
13. Audit privacy/integrity/growth. → Hash chain, field allowlists, pending caps, denial log limits.
14. Prompt-injection claims overstated. → "Reduces risk", tests assert no Portmemo action/config.
15. Supply chain partly pinned. → Hash-locked requirements, npm ci, SHA-pinned Actions,
    least-privilege permissions, audits, dist drift check.
16. (Also) Restore/import can revive forgotten IDs. → Tombstone ledger blocks revival.

Dispositions: all accepted. The optional AI endpoint is retained only because the brief requires
an off-by-default setting; it is inert except an explicit no-user-data test behind the guarded
egress helper.

## 3. Pragmatic engineer

**Verdict:** Approve with changes.

Key findings:
1. No transaction boundary across files/SQLite/processes; stdio is a second process. → OS lock for
   all access, journaled roll-forward transactions, revision, rebuild-every-commit index, fault and
   two-coordinator tests.
2. Pack/token policy not decidable ("?" in plan; contradictions). → Normative matrix, one
   `classify()` function, explicit token scopes, exhaustive tests.
3. Merge can downgrade privacy or exceed limits. → Preview + commit, max sensitivity, explicit
   scope, limit rejection, absorbed superseded cleanup on forget.
4. Parser gate not falsifiable; nested bullets shatter; bold headings/prose. → Ordered precedence
   spec, nested bullets to parent, bold/numbered headings, unknown-section candidates, realistic
   vendor-format labelled fixtures with precision/recall gates.
5. MCP integration last yet drives lifespan/auth/streaming/layering. → M1 spike, `create_app(...,
   mcp_app=None)` composed by interfaces, token context verified, non-buffering stream wrapper.
6. One-session scope unrealistic in this order. → Thin-slice-first milestones, cuts named, MCP
   spike early, required brief scope kept honest.
7. Sensitivity defaults under-protect compensation/medical/visa/finance. → Deterministic
   escalate-only sensitive-term hints with reasons.
8. Budget math/frontend count drift/manual skip. → Server-authoritative preview, exact min = empty
   pack, manual overflow 422, boundary tests incl. emoji/CRLF, no truncation.
9. Forget/approval invariants through import/restore/replay. → Tombstone ledger, approval idempotency
   with `result_record_id`, restore warning/explicit rollback semantics.
10. Front matter derived truth/YAML fragility. → Strict loader, identity/status only, sections
    derived on read, LF normalization, `.gitattributes`.
11. Middleware order/exemptions. → Explicit outer→inner order, route-aware limits, tests.
12. Windows CI/replace/encoding. → Python 3.13, UTF-8, replace retries, Windows test job.
13. Generated types/E2E brittleness/service worker stale API. → Contract tests, minimal SW caching
    never API/MCP, split Playwright specs/smoke, data-testids.
14. Symmetry-only ceremony. → No persisted forgotten status, no alias/snippet duplicate routes.
15. (Also) Retire "forgotten" persisted status. → Accepted.

Dispositions: all accepted. The optional AI endpoint test, CLI surface and copy/polish are the
designated first cuts if time slips; required brief features remain in scope.
