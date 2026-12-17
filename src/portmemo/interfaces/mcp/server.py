"""MCP adapter: same tools over streamable HTTP (bearer token) and local stdio."""

from __future__ import annotations

import json
from typing import Any

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.streamable_http import TransportSecuritySettings

from portmemo.api.bootstrap import AppContext
from portmemo.application import mcp_service, tokens
from portmemo.application.mcp_service import ToolPrincipal
from portmemo.application.ratelimit import SlidingWindowLimiter
from portmemo.core.errors import NotFoundError
from portmemo.core.models import TransferStatus


def _principal_from_context(ctx: AppContext, mcp_ctx: Context[Any, Any], stdio_principal: ToolPrincipal | None) -> ToolPrincipal:
    headers = mcp_ctx.headers or {}
    auth = headers.get("authorization") or headers.get("Authorization")
    if auth:
        raw = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
        with ctx.workspace.session() as session:
            token = tokens.find_active_token(session.state, raw)
        if token is None:
            raise PermissionError("Invalid or revoked MCP token.")
        return mcp_service.principal_from_token(token, channel="http")
    if stdio_principal is not None:
        return stdio_principal
    raise PermissionError("Missing MCP bearer token.")


def build_mcp_server(ctx: AppContext, *, stdio_principal: ToolPrincipal | None = None) -> MCPServer:
    server = MCPServer(
        name="portmemo",
        instructions=(
            "Portmemo is a local context-transfer tool, not a memory vault. Tokens are read-only and bound to one "
            "transfer session. Use get_context for a fresh, budgeted handoff pack; use search_items to find specific "
            "items in that transfer. Private items are never returned. No tool can write, delete or change settings."
        ),
        version="0.1.0",
    )

    @server.tool(
        name="get_context",
        description="Build a fresh handoff context pack from this token's transfer session for a purpose and destination.",
    )
    async def get_context(
        purpose: str,
        mcp_ctx: Context[Any, Any],
        destination: str = "generic",
        budget: int | None = None,
        budget_mode: str = "tokens",
        pack_type: str = "work",
    ) -> str:
        principal = _principal_from_context(ctx, mcp_ctx, stdio_principal)
        result = mcp_service.tool_get_context(
            ctx,
            principal,
            purpose=purpose,
            destination=destination,
            budget=budget,
            budget_mode=budget_mode,
            pack_type=pack_type,
        )
        return json.dumps(result, ensure_ascii=False, indent=2)

    @server.tool(
        name="search_items",
        description="Search the curated items of this token's transfer session. Never returns private items; sensitive items require the token's sensitive grant.",
    )
    async def search_items(query: str, mcp_ctx: Context[Any, Any], scope: str | None = None) -> str:
        principal = _principal_from_context(ctx, mcp_ctx, stdio_principal)
        result = mcp_service.tool_search_items(ctx, principal, query=query, scope=scope)
        return json.dumps(result, ensure_ascii=False, indent=2)

    return server


class _HttpAuthWrapper:
    """ASGI wrapper: validates the bearer token, rate-limits calls and delegates to the SDK app."""

    def __init__(self, inner: Any, ctx: AppContext):
        self.inner = inner
        self.ctx = ctx
        self.limiter = SlidingWindowLimiter(limit=ctx.settings.rate_limit_per_minute, window_seconds=60.0)
        self.auth_failures = SlidingWindowLimiter(limit=10, window_seconds=60.0)

    async def _json(self, send: Any, status: int, code: str, message: str, headers: list[tuple[bytes, bytes]] | None = None) -> None:
        body = json.dumps({"error": {"code": code, "message": message, "details": {}}}).encode("utf-8")
        raw_headers = [
            (b"content-type", b"application/json; charset=utf-8"),
            (b"content-length", str(len(body)).encode()),
            (b"cache-control", b"no-store"),
        ]
        if headers:
            raw_headers.extend(headers)
        await send({"type": "http.response.start", "status": status, "headers": raw_headers})
        await send({"type": "http.response.body", "body": body})

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            await self.inner(scope, receive, send)
            return
        headers = {name.lower(): value for name, value in scope.get("headers", [])}
        raw_auth = headers.get(b"authorization", b"").decode("latin-1", errors="replace")
        raw = raw_auth[7:].strip() if raw_auth.lower().startswith("bearer ") else ""
        with self.ctx.workspace.session() as session:
            token = tokens.find_active_token(session.state, raw)
            transfer = session.state.transfers.get(token.transfer_id) if token else None
            valid = token is not None and transfer is not None and token.revoked_at is None
        client_key = str((scope.get("client") or ("unknown", 0))[0])
        if not valid:
            allowed, retry = self.auth_failures.allow(client_key)
            if not allowed:
                await self._json(send, 429, "rate_limited", "Too many failed authentication attempts.", [(b"retry-after", str(retry).encode())])
                return
            await self._json(send, 401, "unauthorized", "A valid MCP bearer token is required.", [(b"www-authenticate", b"Bearer")])
            return
        assert token is not None
        allowed, retry = self.limiter.allow(token.id)
        if not allowed:
            mcp_service.log_rate_limited(self.ctx, mcp_service.principal_from_token(token), "http")
            await self._json(send, 429, "rate_limited", "Too many MCP calls for this token.", [(b"retry-after", str(retry).encode())])
            return
        await self.inner(scope, receive, send)


def build_http_mcp(ctx: AppContext) -> tuple[Any, Any]:
    """Return (asgi_app_to_mount_at_/mcp, lifespan_callable)."""
    server = build_mcp_server(ctx)
    # Portmemo's MCP tools are simple request/response calls (no server-initiated SSE, sampling or
    # subscriptions). JSON responses + stateless HTTP are reliable behind tunnels and proxies and
    # still enforce the bearer token and rate limit on every request.
    sdk_app = server.streamable_http_app(
        streamable_http_path="/",
        json_response=True,
        stateless_http=True,
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
        max_request_body_size=1024 * 1024,
    )
    wrapper = _HttpAuthWrapper(sdk_app, ctx)

    def lifespan() -> Any:
        return sdk_app.router.lifespan_context(sdk_app)

    return wrapper, lifespan


def stdio_principal_from_args(ctx: AppContext, transfer_id: str | None, *, allow_sensitive: bool = False) -> ToolPrincipal:
    with ctx.workspace.session() as session:
        if transfer_id is None:
            built = sorted(
                (t for t in session.state.transfers.values() if t.status == TransferStatus.BUILT),
                key=lambda t: (t.updated_at, t.id),
                reverse=True,
            )
            if not built:
                raise NotFoundError("No built transfer session exists. Build a transfer first or pass --transfer.")
            transfer = built[0]
        else:
            found = session.state.transfers.get(transfer_id)
            if found is None:
                raise NotFoundError("Transfer not found.")
            transfer = found
    return ToolPrincipal(token_id="stdio", label="stdio", transfer_id=transfer.id, allow_sensitive=allow_sensitive, channel="stdio")
