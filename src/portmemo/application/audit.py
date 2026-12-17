"""Read-only audit queries."""

from __future__ import annotations

from typing import Any

from portmemo.application.context import AppContext


def list_events(ctx: AppContext, *, event_type: str | None = None, actor: str | None = None, limit: int = 200, offset: int = 0) -> dict[str, Any]:
    with ctx.workspace.session() as session:
        all_events = list(session.state.audit)
    events = all_events
    if event_type:
        events = [e for e in events if e.type == event_type]
    if actor:
        events = [e for e in events if e.actor == actor]
    total = len(events)
    page = list(reversed(events))[offset : offset + max(1, min(limit, 1000))]
    return {"total": total, "events": [e.model_dump(mode="json") for e in page], "types": sorted({e.type for e in all_events})}
