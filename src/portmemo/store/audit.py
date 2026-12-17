"""Hash-chained, content-free audit log helpers."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from portmemo.core.errors import IntegrityError
from portmemo.core.models import AuditEvent

GENESIS = "0" * 64


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def event_hash(prev_hash: str, *, seq: int, at: str, type: str, actor: str, data: dict[str, Any]) -> str:
    body = _canonical({"seq": seq, "at": at, "type": type, "actor": actor, "data": data})
    return hashlib.sha256((prev_hash + body).encode("utf-8")).hexdigest()


def make_event(
    previous: AuditEvent | None, *, event_type: str, actor: str, at: str, data: dict[str, Any]
) -> AuditEvent:
    seq = 1 if previous is None else previous.seq + 1
    prev_hash = GENESIS if previous is None else previous.hash
    digest = event_hash(prev_hash, seq=seq, at=at, type=event_type, actor=actor, data=data)
    return AuditEvent(seq=seq, at=at, type=event_type, actor=actor, data=data, prev_hash=prev_hash, hash=digest)


def dump_audit(events: list[AuditEvent]) -> str:
    if not events:
        return ""
    return "\n".join(json.dumps(event.model_dump(mode="json"), ensure_ascii=False, sort_keys=True) for event in events) + "\n"


def parse_audit(text: str) -> list[AuditEvent]:
    events: list[AuditEvent] = []
    previous: AuditEvent | None = None
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            event = AuditEvent.model_validate_json(line)
        except Exception as exc:  # noqa: BLE001
            raise IntegrityError("Audit log contains an invalid event.", details={"line": number}) from exc
        expected_seq = 1 if previous is None else previous.seq + 1
        expected_prev = GENESIS if previous is None else previous.hash
        if event.seq != expected_seq or event.prev_hash != expected_prev:
            raise IntegrityError("Audit log chain is broken.", details={"line": number})
        expected_hash = event_hash(
            event.prev_hash, seq=event.seq, at=event.at, type=event.type, actor=event.actor, data=event.data
        )
        if event.hash != expected_hash:
            raise IntegrityError("Audit log hash mismatch.", details={"line": number})
        events.append(event)
        previous = event
    return events
