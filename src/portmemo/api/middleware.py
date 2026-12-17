"""One outer ASGI security middleware: headers -> host -> auth -> CSRF -> body caps -> app.

Order is deliberate and tested. `/mcp` is exempt from the API bearer/CSRF rules because its own
wrapper always requires an MCP token; Host, security headers and the streamed body cap still apply.
"""

from __future__ import annotations

import hmac
import json
import secrets
from typing import Any
from urllib.parse import urlsplit

from portmemo.api.errors import error_body
from portmemo.application.ratelimit import SlidingWindowLimiter

API_BODY_LIMIT = 2 * 1024 * 1024
BACKUP_BODY_LIMIT = 32 * 1024 * 1024
MCP_BODY_LIMIT = 1 * 1024 * 1024

SECURITY_HEADERS: tuple[tuple[bytes, bytes], ...] = (
    (
        b"content-security-policy",
        b"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        b"connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
    ),
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"referrer-policy", b"no-referrer"),
    (b"permissions-policy", b"camera=(), microphone=(), geolocation=(), payment=(), usb=()"),
    (b"cross-origin-opener-policy", b"same-origin"),
    (b"cross-origin-resource-policy", b"same-origin"),
)

_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
_WRITE_CLIENT_HEADER = "x-portmemo-client"


class SecurityMiddleware:
    def __init__(self, app: Any, settings: Any):
        self.app = app
        self.settings = settings
        self.hosts = {h.lower() for h in settings.host_allowlist()}
        self.origins = {o.rstrip("/") for o in settings.effective_origins()}
        self.auth_failures = SlidingWindowLimiter(limit=10, window_seconds=60.0)

    async def _send_json(
        self, send: Any, status: int, code: str, message: str, headers: list[tuple[bytes, bytes]] | None = None
    ) -> None:
        body = json.dumps(error_body(code, message), ensure_ascii=False).encode("utf-8")
        start_headers = [(b"content-type", b"application/json; charset=utf-8"), (b"content-length", str(len(body)).encode())]
        if headers:
            start_headers.extend(headers)
        await send({"type": "http.response.start", "status": status, "headers": start_headers})
        await send({"type": "http.response.body", "body": body})

    def _host_ok(self, raw_host: str | None) -> bool:
        if not raw_host:
            return False
        return raw_host.strip().lower() in self.hosts

    def _origin_ok(self, origin: str | None) -> bool:
        if origin is None:
            return True
        if origin.strip().lower() == "null" or not origin.strip():
            return False
        parsed = urlsplit(origin.strip())
        if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
            return False
        if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
            return False
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        host = parsed.hostname.lower()
        if ":" in host:
            host = f"[{host}]"
        normalized = f"{parsed.scheme}://{host}:{port}"
        default_port = (parsed.scheme == "https" and port == 443) or (parsed.scheme == "http" and port == 80)
        plain = f"{parsed.scheme}://{host}"
        return normalized in self.origins or (default_port and plain in self.origins)

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path = scope.get("path", "")
        if path == "/mcp":
            scope = {**scope, "path": "/mcp/", "raw_path": b"/mcp/"}
        method = scope.get("method", "GET").upper()
        request_id = secrets.token_hex(8)
        no_store = path.startswith("/api/") or path == "/api" or path.startswith("/mcp")

        async def send_with_headers(message: dict[str, Any]) -> None:
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                existing = {name.lower() for name, _ in headers}
                for name, value in SECURITY_HEADERS:
                    if name not in existing:
                        headers.append((name, value))
                if no_store and b"cache-control" not in existing:
                    headers = [(n, v) for n, v in headers if n.lower() != b"cache-control"]
                    headers.append((b"cache-control", b"no-store"))
                headers.append((b"x-request-id", request_id.encode("ascii")))
                message = {**message, "headers": headers}
            await send(message)

        headers_raw = {name.lower(): value for name, value in scope.get("headers", [])}
        host = headers_raw.get(b"host", b"").decode("latin-1", errors="replace") if b"host" in headers_raw else None
        if not self._host_ok(host):
            await self._send_json(send_with_headers, 400, "invalid_host", "Host header is not allowed.")
            return

        if path.startswith("/api/"):
            if self.settings.auth_token:
                client_key = (scope.get("client") or ("unknown", 0))[0]
                allowed, retry = self.auth_failures.allow(str(client_key))
                if not allowed:
                    await self._send_json(
                        send_with_headers, 429, "rate_limited", "Too many failed authentication attempts.", [(b"retry-after", str(retry).encode())]
                    )
                    return
                auth = headers_raw.get(b"authorization", b"").decode("latin-1", errors="replace")
                expected = f"Bearer {self.settings.auth_token}"
                if not hmac.compare_digest(auth.encode("utf-8"), expected.encode("utf-8")):
                    await self._send_json(
                        send_with_headers, 401, "unauthorized", "A valid bearer token is required.", [(b"www-authenticate", b"Bearer")]
                    )
                    return
            if method not in _SAFE_METHODS:
                client_header = headers_raw.get(_WRITE_CLIENT_HEADER.encode("ascii"), b"").decode("latin-1").strip().lower()
                if client_header not in ("web", "cli"):
                    await self._send_json(send_with_headers, 403, "csrf_guard", "Missing X-Portmemo-Client header on a write request.")
                    return
                content_type = headers_raw.get(b"content-type", b"").decode("latin-1").lower()
                if not content_type.startswith("application/json"):
                    await self._send_json(send_with_headers, 415, "unsupported_media_type", "Writes must use application/json.")
                    return
                origin = headers_raw.get(b"origin", b"").decode("latin-1") if b"origin" in headers_raw else None
                if not self._origin_ok(origin):
                    await self._send_json(send_with_headers, 403, "invalid_origin", "Origin is not allowed for local writes.")
                    return
                fetch_site = headers_raw.get(b"sec-fetch-site", b"").decode("latin-1").strip().lower() if b"sec-fetch-site" in headers_raw else None
                if fetch_site and fetch_site not in ("same-origin", "none"):
                    await self._send_json(send_with_headers, 403, "invalid_origin", "Cross-site writes are not allowed.")
                    return

        limit: int | None = None
        if path.startswith("/api/"):
            limit = BACKUP_BODY_LIMIT if path == "/api/restore/encrypted" else API_BODY_LIMIT
        elif path == "/mcp" or path.startswith("/mcp/"):
            if method not in _SAFE_METHODS:
                limit = MCP_BODY_LIMIT
        if limit is not None and method not in _SAFE_METHODS:
            content_encoding = headers_raw.get(b"content-encoding", b"identity").decode("latin-1").strip().lower()
            if content_encoding not in ("", "identity"):
                await self._send_json(send_with_headers, 415, "unsupported_encoding", "Content-Encoding is not supported.")
                return
            declared = headers_raw.get(b"content-length")
            if declared is not None:
                try:
                    if int(declared) > limit:
                        await self._send_json(send_with_headers, 413, "payload_too_large", "Request body is too large.")
                        return
                except ValueError:
                    await self._send_json(send_with_headers, 400, "bad_request", "Invalid Content-Length.")
                    return
            chunks: list[bytes] = []
            total = 0
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                if message["type"] != "http.request":
                    continue
                chunk = message.get("body", b"")
                total += len(chunk)
                if total > limit:
                    await self._send_json(send_with_headers, 413, "payload_too_large", "Request body is too large.")
                    return
                chunks.append(chunk)
                if not message.get("more_body", False):
                    break
            body = b"".join(chunks)

            async def replay_receive() -> dict[str, Any]:
                return {"type": "http.request", "body": body, "more_body": False}

            await self.app(scope, replay_receive, send_with_headers)
            return
        await self.app(scope, receive, send_with_headers)


__all__ = ["API_BODY_LIMIT", "BACKUP_BODY_LIMIT", "MCP_BODY_LIMIT", "SecurityMiddleware"]
