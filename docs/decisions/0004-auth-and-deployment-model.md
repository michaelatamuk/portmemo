# 0004 — Auth and deployment model

**Status:** accepted (transfer-first pivot, 2026-12-17)

## Context

By default Portmemo is a single-user local app bound to `127.0.0.1`. It must also be deployable
behind a tunnel for remote use without exposing an unauthenticated write surface or a conflicting
Authorization header for MCP.

## Decision

- Loopback default. Host header allowlist includes loopback, explicit `PORTMEMO_ALLOWED_HOSTS` and
  their `host:port` forms; browser writes require `X-Portmemo-Client: web|cli`, JSON content type,
  same-origin `Origin` (exact scheme/host/port) and a same-origin `Sec-Fetch-Site` when present.
- Optional API bearer (`PORTMEMO_AUTH_TOKEN`) and non-loopback binds require the token plus
  `PORTMEMO_ALLOWED_HOSTS` and either TLS-proxy acknowledgement or explicit insecure-LAN opt-in.
- Remote deployment pattern (same as sibling projects on the shared server):
  `Internet -> Cloudflare quick/named tunnel (HTTPS) -> Caddy on 127.0.0.1:<site port> -> Portmemo
  on 127.0.0.1:<app port>`. Caddy shares the `michael` Basic Auth hash with the other sites and
  forwards `Host: 127.0.0.1:<app port>` upstream; the public origin is listed in
  `PORTMEMO_ALLOWED_ORIGINS` for CSRF checks.
- `/mcp` bypasses Caddy Basic Auth (a client cannot send both Basic and Bearer in one Authorization
  header) and is always protected by Portmemo's own read-only MCP bearer tokens: hashed at rest,
  bound to one built transfer, per-token rate limit, per-request auth, revocation effective
  immediately. MCP transport is stateless JSON (no SSE requirement), which is reliable behind
  tunnels/proxies.
- Security headers on every response, `no-store` on API/MCP, body caps, no access log in the
  runner, no CORS, error bodies without input/tracebacks. Optional AI endpoint is off by default and
  only an explicit guarded no-user-data test leaves the machine.

## Consequences

- Web login is shared with the sibling sites; MCP credentials remain per-transfer Portmemo tokens.
- Quick tunnels have ephemeral hostnames and `nohup` processes are not systemd units; for a stable
  production URL use a named tunnel and a restart script/service that updates allowed origins.
