"""Onboarding, local status and transfer-first local metrics (no telemetry)."""

from __future__ import annotations

from typing import Any

from portmemo.application.context import AppContext
from portmemo.core.errors import ConflictError
from portmemo.core.models import Profile
from portmemo.version import __version__


def initialize(ctx: AppContext, *, demo: bool = False, actor: str = "local-user") -> dict[str, Any]:
    with ctx.workspace.session() as session:
        if session.state.profile.initialized:
            raise ConflictError("Portmemo is already set up in this folder.", code="already_initialized")
        now = ctx.now_iso()
        session.set_profile(Profile(initialized=True, demo=demo, created_at=now))
        if demo:
            from portmemo.application.demo import seed_demo

            seed_demo(session, ctx)
        else:
            session.add_audit("passport.created", actor, {"demo": False})
    return {"initialized": True, "demo": demo}


def mark_first_transfer(session: Any, ctx: AppContext) -> None:
    if session.state.profile.first_memory_at is None:
        session.set_profile(session.state.profile.model_copy(update={"first_memory_at": ctx.now_iso()}))


def mark_first_handoff(session: Any, ctx: AppContext) -> None:
    if session.state.profile.first_pack_at is None:
        session.set_profile(session.state.profile.model_copy(update={"first_pack_at": ctx.now_iso()}))


def _seconds_between(start: str | None, end: str | None) -> float | None:
    if not start or not end:
        return None
    from datetime import datetime

    try:
        delta = datetime.fromisoformat(end.replace("Z", "+00:00")) - datetime.fromisoformat(start.replace("Z", "+00:00"))
    except ValueError:
        return None
    return round(max(0.0, delta.total_seconds()), 2)


def local_metrics(ctx: AppContext) -> dict[str, Any]:
    with ctx.workspace.session() as session:
        state = session.state
        profile = state.profile
        demo = profile.demo
        real_transfers = [t for t in state.transfers.values() if not t.demo and not demo]
        handoffs = [p for t in real_transfers for p in t.packs]
        return {
            "demo": demo,
            "counts_included_in_metrics": not demo,
            "transfers_in_vault": len(state.transfers),
            "items_in_vault": sum(len(t.items) for t in state.transfers.values()),
            "transfers": 0 if demo else len(real_transfers),
            "handoffs_generated": 0 if demo else sum(1 for e in state.audit if e.type == "handoff.generated" and e.actor != "system"),
            "saved_handoffs_in_vault": sum(len(t.packs) for t in state.transfers.values()),
            "active_mcp_tokens": sum(1 for t in state.tokens if t.revoked_at is None),
            "time_to_first_transfer_seconds": _seconds_between(profile.created_at, profile.first_memory_at),
            "time_to_first_handoff_seconds": _seconds_between(profile.created_at, profile.first_pack_at),
            "handoff_ids": [p.id for p in handoffs],
        }


def app_status(ctx: AppContext) -> dict[str, Any]:
    metrics = local_metrics(ctx)
    with ctx.workspace.session() as session:
        profile = session.state.profile
        warnings = list(session.state.warnings)
    from portmemo.store.index import index_warnings

    warnings = warnings or index_warnings(ctx.workspace.paths)
    return {
        "app": "Portmemo",
        "version": __version__,
        "initialized": profile.initialized,
        "demo": profile.demo,
        "home": str(ctx.settings.home),
        "local_only": True,
        "api_auth_required": ctx.settings.api_auth_required,
        "mcp_url": "/mcp",
        "metrics": metrics,
        "warnings": warnings,
        "positioning": "Portmemo is a local context-transfer wizard. It is not a memory vault: transfer sessions are working copies you can delete.",
        "privacy": {
            "outbound_calls_by_default": False,
            "telemetry": False,
            "accounts": False,
            "what_leaves_your_machine": "Nothing, by default. Transfer sessions, handoff packs and audit stay in your local Portmemo folder.",
        },
    }
