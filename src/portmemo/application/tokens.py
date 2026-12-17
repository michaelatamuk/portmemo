"""Read-only MCP tokens bound to one built transfer session."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from typing import Any

from portmemo.application.context import AppContext
from portmemo.core.errors import ConflictError, DomainValidationError, NotFoundError, SecretDetectedError
from portmemo.core.ids import is_valid_id, new_id
from portmemo.core.models import TokenCreate, TokenRecord, TransferStatus
from portmemo.core.secrets import categories_only

TOKEN_PREFIX = "psp_"


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def public_token(record: TokenRecord, transfer_title: str | None = None) -> dict[str, Any]:
    payload = record.model_dump(mode="json", exclude={"token_hash"})
    payload["active"] = record.revoked_at is None
    payload["transfer_title"] = transfer_title
    return payload


def find_active_token(state: Any, raw_token: str | None) -> TokenRecord | None:
    if not isinstance(raw_token, str) or not raw_token.startswith(TOKEN_PREFIX) or not (20 <= len(raw_token) <= 120):
        return None
    digest = hash_token(raw_token)
    for record in state.tokens:
        if record.revoked_at is None and hmac.compare_digest(record.token_hash, digest):
            return record
    return None


def _titles(state: Any) -> dict[str, str]:
    return {t.id: t.title for t in state.transfers.values()}


def list_tokens(ctx: AppContext) -> list[dict[str, Any]]:
    with ctx.workspace.session() as session:
        titles = _titles(session.state)
        tokens = sorted(session.state.tokens, key=lambda t: t.created_at, reverse=True)
        return [public_token(t, titles.get(t.transfer_id)) for t in tokens]


def create_token(ctx: AppContext, data: TokenCreate | dict[str, Any], *, actor: str = "local-user") -> dict[str, Any]:
    payload = data if isinstance(data, TokenCreate) else TokenCreate.model_validate(data)
    if categories_only(payload.label):
        raise SecretDetectedError("Token label looks like it contains a secret.", details={"fields": {"label": ["api_token"]}})
    with ctx.workspace.session() as session:
        state = session.state
        transfer = state.transfers.get(payload.transfer_id)
        if transfer is None:
            raise NotFoundError("Transfer session not found.")
        if transfer.status != TransferStatus.BUILT:
            raise ConflictError("Build the transfer before creating an MCP token for it.", code="transfer_not_built")
        raw = TOKEN_PREFIX + secrets.token_urlsafe(32)
        record = TokenRecord(
            id=new_id("tok"),
            label=payload.label,
            prefix=raw[:8],
            token_hash=hash_token(raw),
            transfer_id=payload.transfer_id,
            allow_sensitive=payload.allow_sensitive,
            created_at=ctx.now_iso(),
        )
        session.set_tokens([*state.tokens, record])
        session.add_audit(
            "token.created",
            actor,
            {"token_id": record.id, "prefix": record.prefix, "transfer_id": record.transfer_id, "allow_sensitive": record.allow_sensitive},
        )
        return {"token": public_token(record, transfer.title), "raw_token": raw}


def revoke_token(ctx: AppContext, token_id: str, *, actor: str = "local-user") -> dict[str, Any]:
    if not is_valid_id(token_id, "tok"):
        raise NotFoundError("Token not found.")
    with ctx.workspace.session() as session:
        tokens = list(session.state.tokens)
        target = next((t for t in tokens if t.id == token_id), None)
        if target is None:
            raise NotFoundError("Token not found.")
        if target.revoked_at is None:
            updated = target.model_copy(update={"revoked_at": ctx.now_iso()})
            tokens = [updated if t.id == token_id else t for t in tokens]
            session.set_tokens(tokens)
            session.add_audit("token.revoked", actor, {"token_id": token_id, "transfer_id": target.transfer_id})
            target = updated
        return {"token": public_token(target, _titles(session.state).get(target.transfer_id)), "revoked": True}
