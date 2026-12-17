"""SDK-independent MCP tool logic. Tokens are read-only and bound to exactly one transfer session."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

from portmemo.application.context import AppContext
from portmemo.core.errors import DomainValidationError, NotFoundError, PortmemoError, PolicyError
from portmemo.core.models import Destination, PackType, Sensitivity, TokenRecord, Transfer
from portmemo.core.packs import PackRequest, compose_pack
from portmemo.core.policy import AccessPrincipal, is_stale, token_can_read
from portmemo.core.search import search_score

TOOL_NAMES = ("get_context", "search_items")
DEFAULT_MCP_TOKEN_BUDGET = 1500


@dataclass(frozen=True)
class ToolPrincipal:
    token_id: str
    label: str
    transfer_id: str
    allow_sensitive: bool = False
    channel: str = "http"

    @property
    def actor(self) -> str:
        return f"mcp:{self.token_id}"


def principal_from_token(token: TokenRecord, channel: str = "http") -> ToolPrincipal:
    return ToolPrincipal(
        token_id=token.id,
        label=token.label,
        transfer_id=token.transfer_id,
        allow_sensitive=token.allow_sensitive,
        channel=channel,
    )


def _audit(ctx: AppContext, principal: ToolPrincipal, tool: str, outcome: str, started: float, **extra: Any) -> None:
    data: dict[str, Any] = {"tool": tool, "outcome": outcome, "duration_ms": int((time.monotonic() - started) * 1000), **extra}
    with ctx.workspace.session() as session:
        session.add_audit("mcp.call", principal.actor, data)


def log_rate_limited(ctx: AppContext, principal: ToolPrincipal, tool: str) -> None:
    with ctx.workspace.session() as session:
        session.add_audit("mcp.denied", principal.actor, {"tool": tool, "reason": "rate_limited"})


def _touch_token(session: Any, ctx: AppContext, token_id: str) -> None:
    now = ctx.now_iso()
    tokens = [t.model_copy(update={"last_used_at": now}) if t.id == token_id else t for t in session.state.tokens]
    session.set_tokens(tokens)


def _transfer_for(ctx: AppContext, session: Any, principal: ToolPrincipal) -> Transfer:
    transfer = session.state.transfers.get(principal.transfer_id)
    if transfer is None:
        raise NotFoundError("The transfer session for this token no longer exists.")
    return transfer


def tool_get_context(
    ctx: AppContext,
    principal: ToolPrincipal,
    *,
    purpose: str,
    destination: str,
    budget: int | None = None,
    budget_mode: str = "tokens",
    pack_type: str = "work",
) -> dict[str, Any]:
    started = time.monotonic()
    try:
        try:
            request = PackRequest(
                destination=Destination(destination),
                purpose=purpose,
                pack_type=PackType(pack_type),
                budget_mode=budget_mode,  # type: ignore[arg-type]
                budget_value=budget if budget is not None else DEFAULT_MCP_TOKEN_BUDGET,
                allow_sensitive=False,
                allow_private=False,
            )
        except Exception as exc:  # noqa: BLE001
            raise DomainValidationError("Invalid get_context arguments.", details={"reason": str(exc).splitlines()[0]}) from exc
        with ctx.workspace.session() as session:
            transfer = _transfer_for(ctx, session, principal)
            access = AccessPrincipal(scopes=None, allow_sensitive=principal.allow_sensitive, mcp=True)
            composed = compose_pack(list(transfer.items), request, ctx.now_iso(), today=ctx.today(), principal=access)
            session.add_audit(
                "handoff.generated",
                principal.actor,
                {
                    "transfer_id": transfer.id,
                    "pack_id": None,
                    "destination": request.destination.value,
                    "pack_type": request.pack_type.value,
                    "budget_mode": request.budget_mode.value,
                    "budget_value": request.budget_value,
                    "selected_count": len(composed.included_record_ids),
                    "selected_record_ids": composed.included_record_ids,
                    "private_included": False,
                    "estimated_tokens": composed.estimated_tokens,
                    "character_count": composed.character_count,
                    "source": "mcp",
                },
            )
            _touch_token(session, ctx, principal.token_id)
        result = {
            "content": composed.content,
            "estimated_tokens": composed.estimated_tokens,
            "character_count": composed.character_count,
            "budget_mode": composed.budget_mode.value,
            "budget_value": composed.budget_value,
            "item_count": len(composed.included_record_ids),
            "item_ids": composed.included_record_ids,
            "destination": composed.destination.value,
            "pack_type": composed.pack_type.value,
            "transfer_id": principal.transfer_id,
            "generated_at": composed.generated_at,
            "note": "Freshly composed from this transfer session only. Private items are never returned; sensitive items are never included in MCP context packs.",
        }
        _audit(ctx, principal, "get_context", "ok", started, item_count=len(composed.included_record_ids), estimated_tokens=composed.estimated_tokens)
        return result
    except PortmemoError as exc:
        try:
            _audit(ctx, principal, "get_context", "denied" if isinstance(exc, PolicyError) else "error", started, error_code=exc.code)
        except Exception:  # noqa: BLE001
            pass
        raise


def tool_search_items(ctx: AppContext, principal: ToolPrincipal, *, query: str, scope: str | None = None) -> dict[str, Any]:
    started = time.monotonic()
    try:
        if not isinstance(query, str) or not query.strip() or len(query) > 200:
            raise DomainValidationError("query must be 1-200 characters.")
        with ctx.workspace.session() as session:
            transfer = _transfer_for(ctx, session, principal)
            all_scopes = frozenset(item.scope for item in transfer.items)
            readable = [
                item
                for item in transfer.items
                if token_can_read(item, allowed_scopes=all_scopes, allow_sensitive=principal.allow_sensitive, today=ctx.today())
            ]
            if scope is not None:
                if scope not in all_scopes:
                    raise PolicyError("That scope is not part of this transfer session.", code="scope_not_allowed")
                readable = [item for item in readable if item.scope == scope]
            scored = [(search_score(item, query), item) for item in readable]
            scored = [(s, item) for s, item in scored if s > 0]
            scored.sort(key=lambda pair: (-pair[0], -pair[1].confidence, pair[1].id))
            results = [
                {
                    "id": item.id,
                    "kind": item.kind.value,
                    "subject": item.subject,
                    "statement": item.statement,
                    "details": item.details,
                    "tags": item.tags,
                    "scope": item.scope,
                    "sensitivity": item.sensitivity.value,
                    "source": item.source.value,
                    "confidence": item.confidence,
                    "stale": is_stale(item, ctx.now_iso(), ctx.today()),
                }
                for _, item in scored[:20]
            ]
            _touch_token(session, ctx, principal.token_id)
        result = {"query": query.strip(), "scope": scope, "count": len(results), "results": results, "transfer_id": principal.transfer_id}
        _audit(ctx, principal, "search_items", "ok", started, result_count=len(results))
        return result
    except PortmemoError as exc:
        try:
            _audit(ctx, principal, "search_items", "denied" if isinstance(exc, PolicyError) else "error", started, error_code=exc.code)
        except Exception:  # noqa: BLE001
            pass
        raise


__all__ = ["DEFAULT_MCP_TOKEN_BUDGET", "TOOL_NAMES", "ToolPrincipal", "log_rate_limited", "principal_from_token"]
