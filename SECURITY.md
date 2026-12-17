# Portmemo security

## Reporting a vulnerability

Please report security issues privately through GitHub's Security tab on `michaelatamuk/portmemo` rather than opening a public issue with exploit details. Include reproduction steps, version/commit and impact. This is a local-first single-user project maintained on a best-effort basis.

## Default posture

- Bind `127.0.0.1:8765`. No account, no cloud backend, no telemetry.
- Host allowlist (`127.0.0.1`, `localhost`, `[::1]` with the configured port). Invalid Host headers are rejected.
- API writes require `X-Portmemo-Client: web|cli`, JSON content type, a valid same-origin `Origin` when present (never `null`), and a non-cross-site `Sec-Fetch-Site` when present. No CORS headers are sent.
- Security headers on every response, including errors: CSP, `nosniff`, `DENY`, `no-referrer`, restrictive Permissions-Policy, COOP/CORP.
- `Cache-Control: no-store` on `/api/*` and `/mcp`.
- Body caps: 2 MB API, 32 MB encrypted restore only, 1 MB MCP requests; non-identity Content-Encoding rejected.
- Uvicorn access logging is disabled in the `portmemo serve` runner.

## MCP tokens

- Tokens are read-only, bound to one built transfer session, prefixed `psp_`, shown once, stored only as SHA-256 hashes and revocable.
- `/mcp` always requires a bearer token, even on loopback. Auth failures are throttled; valid calls use a per-token sliding-window rate limit.
- Each tool call revalidates the bearer token from the SDK request context, so revocation applies without restart.
- Tool allowlist: `get_context`, `search_items`. There are no write, delete, proposal, shell, file or HTTP tools. Private items are never returned; sensitive search requires the token's sensitive grant; `get_context` never includes sensitive items.
- Stdio MCP is local OS trust. It binds to one transfer (latest built by default), is read-only, and accepts `--allow-sensitive` explicitly.

## Data integrity

- Every mutation runs under a per-home OS lock plus a journaled roll-forward transaction; SQLite is rebuilt from files after each commit and on recovery. Interrupted writes recover safely.
- IDs are validated; managed paths come only from validated IDs; static serving is confined to the bundled `dist/` directory.
- Vault import validates schemas, skips existing IDs, redacts detected secrets and never imports tokens. Backup archives enforce exact scrypt/AES-GCM parameters, size/entry/ratio/path bounds; restore is explicit, revokes all tokens, resets optional AI settings and runs in one journaled transaction.

## Remote / LAN exposure

Binding a non-loopback host is refused unless all are set:

- `PORTMEMO_AUTH_TOKEN` (at least 24 characters; required on every `/api/*` call, compared in constant time),
- `PORTMEMO_ALLOWED_HOSTS` (explicit comma-separated hosts),
- `PORTMEMO_TLS_TERMINATED=1` when a TLS reverse proxy/tunnel terminates TLS, **or** `PORTMEMO_ALLOW_INSECURE_LAN=1` to acknowledge plaintext HTTP on a trusted network.

Prefer an HTTPS tunnel or reverse proxy to `127.0.0.1` for phone/PWA or remote use. Wildcard binds are rejected. There are no cookies; the UI keeps a configured API bearer token in `sessionStorage` only.

## Known limitations

- Secret detection is best-effort, not a guarantee.
- Files are plaintext at rest; rely on OS full-disk encryption.
- `/mcp` SSE streams check token revocation before forwarding chunks; an idle stream closes at the next send rather than being force-cancelled instantly.
- Optional AI endpoint DNS is checked before the request but not pinned against DNS rebinding; the endpoint is off by default and only an explicit no-user-data test uses it.
- Single-user local threat model; no multi-tenant isolation, audit tamper-proofing against a local admin, or hardware-backed key storage.
