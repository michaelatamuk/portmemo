"""The single eligibility and authorization policy used by API, CLI, MCP and tests."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal

from portmemo.core.models import MemoryRecord, PackType, Sensitivity, Status

Decision = Literal["auto", "manual", "manual_only", "denied"]

REASON_MESSAGES: dict[str, str] = {
    "status": "Only active memories can be used.",
    "expired": "This memory is expired; confirm or update it first.",
    "excluded": "Manually excluded from this pack.",
    "scope_not_allowed": "Outside this token's allowed scopes.",
    "private_never_mcp": "Private memories are never returned over MCP.",
    "private_never_work": "Private memories are never included in work packs.",
    "private_manual_only": "Private memories must be explicitly selected by a human.",
    "private_requires_allow": "Private memories require the explicit private-memory switch.",
    "private_confirmation_required": "Private memories require preview confirmation before saving.",
    "sensitive_not_allowed": "Sensitive memories are off unless explicitly allowed.",
    "sensitive_never_auto": "Sensitive memories are never selected automatically.",
    "sensitive_never_auto_mcp": "Sensitive memories are not returned by MCP context packs.",
    "out_of_scope": "Outside this request's automatic scope.",
}


@dataclass(frozen=True)
class AccessPrincipal:
    """Authorization context. UI/CLI use None (local human). MCP uses explicit grants."""

    scopes: frozenset[str] | None
    allow_sensitive: bool = False
    mcp: bool = False


@dataclass(frozen=True)
class Eligibility:
    decision: Decision
    reason: str
    detail: str

    @property
    def eligible(self) -> bool:
        return self.decision != "denied"


def is_expired(record: MemoryRecord, today: date) -> bool:
    return bool(record.expires_at and record.expires_at <= today.isoformat())


def is_stale(record: MemoryRecord, now_iso: str, today: date, *, stale_days: int = 180) -> bool:
    """Stale = expired or not confirmed within 180 days."""
    from datetime import datetime

    if is_expired(record, today):
        return True
    now = datetime.fromisoformat(now_iso.replace("Z", "+00:00"))
    confirmed = datetime.fromisoformat(record.last_confirmed.replace("Z", "+00:00"))
    return (now - confirmed).days >= stale_days


def is_auto_scope(scope: str, pack_type: PackType) -> bool:
    if pack_type == PackType.WORK:
        return scope == "work" or scope.startswith("project:")
    return scope == "personal"


def classify(
    record: MemoryRecord,
    *,
    pack_type: PackType,
    allow_sensitive: bool,
    allow_private: bool,
    include_ids: tuple[str, ...] | list[str] | set[str],
    exclude_ids: tuple[str, ...] | list[str] | set[str],
    has_private_confirmation: bool,
    today: date,
    principal: AccessPrincipal | None = None,
    generated_at: str = "",
) -> Eligibility:
    """Return auto / manual / manual_only / denied with a stable reason code."""

    def deny(reason: str) -> Eligibility:
        return Eligibility("denied", reason, REASON_MESSAGES.get(reason, reason))

    included = record.id in include_ids
    if record.status != Status.ACTIVE:
        return deny("status")
    if is_expired(record, today):
        return deny("expired")
    if record.id in exclude_ids:
        return deny("excluded")
    if principal is not None and principal.scopes is not None and record.scope not in principal.scopes:
        return deny("scope_not_allowed")

    effective_sensitive = bool(allow_sensitive and (principal is None or principal.allow_sensitive))
    is_mcp = bool(principal is not None and principal.mcp)

    if record.sensitivity == Sensitivity.PRIVATE:
        if is_mcp:
            return deny("private_never_mcp")
        if pack_type == PackType.WORK:
            return deny("private_never_work")
        if not included:
            return deny("private_manual_only")
        if not allow_private:
            return deny("private_requires_allow")
        if not has_private_confirmation:
            return deny("private_confirmation_required")
        return Eligibility("manual", "private_included", "Explicitly included private memory (personal pack).")

    if record.sensitivity == Sensitivity.SENSITIVE:
        if not effective_sensitive:
            return deny("sensitive_not_allowed")
        if is_mcp:
            return deny("sensitive_never_auto_mcp")
        if included:
            return Eligibility("manual", "sensitive_manual", "Explicitly included sensitive memory.")
        return deny("sensitive_never_auto")

    # Normal sensitivity
    if included and not is_mcp:
        return Eligibility("manual", "manual", "Manually included.")
    if is_auto_scope(record.scope, pack_type):
        return Eligibility("auto", "auto", "Eligible for automatic selection.")
    if is_mcp:
        return deny("out_of_scope")
    return Eligibility("manual_only", "scope_manual", "Outside automatic scope; can be added manually.")


def token_can_read(
    record: MemoryRecord,
    *,
    allowed_scopes: frozenset[str],
    allow_sensitive: bool,
    today: date,
) -> bool:
    """Read/search/profile policy for MCP non-pack reads."""
    if record.status != Status.ACTIVE:
        return False
    if is_expired(record, today):
        return False
    if record.scope not in allowed_scopes:
        return False
    if record.sensitivity == Sensitivity.PRIVATE:
        return False
    if record.sensitivity == Sensitivity.SENSITIVE and not allow_sensitive:
        return False
    return True
