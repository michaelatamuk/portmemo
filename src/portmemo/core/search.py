"""Deterministic memory search and filtering over indexed records."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from portmemo.core.models import MemoryRecord, Sensitivity, Source, Status
from portmemo.core.policy import is_expired, is_stale

_TOKEN_RE = re.compile(r"[a-z0-9]{2,}")


@dataclass(frozen=True)
class MemoryFilters:
    q: str = ""
    kind: str | None = None
    scope: str | None = None
    sensitivity: str | None = None
    status: str | None = None
    source: str | None = None
    document_id: str | None = None
    tag: str | None = None
    stale: bool | None = None
    include_forgotten: bool = False


def search_score(record: MemoryRecord, query: str) -> float:
    terms = _TOKEN_RE.findall(query.lower())
    if not terms:
        return 0.0
    score = 0.0
    subject = record.subject.lower()
    statement = record.statement.lower()
    details = record.details.lower()
    tags = " ".join(record.tags)
    section = (record.section or "").lower()
    for term in terms:
        if term in tags or term == record.kind.value:
            score += 4.0
        if term in subject:
            score += 3.0
        if term in statement:
            score += 2.5
        if term in details:
            score += 0.75
        if term in section:
            score += 0.5
    if query.lower().strip() in statement or query.lower().strip() in subject:
        score += 2.0
    return score


def matches_filters(record: MemoryRecord, filters: MemoryFilters, now_iso: str, today: date) -> bool:
    if filters.kind and record.kind.value != filters.kind:
        return False
    if filters.scope and record.scope != filters.scope:
        return False
    if filters.sensitivity and record.sensitivity.value != filters.sensitivity:
        return False
    if filters.status and record.status.value != filters.status:
        return False
    if filters.source and record.source.value != filters.source:
        return False
    if filters.document_id and record.document_id != filters.document_id:
        return False
    if filters.tag and filters.tag not in record.tags:
        return False
    if filters.stale is True and not is_stale(record, now_iso, today):
        return False
    if filters.stale is False and is_stale(record, now_iso, today):
        return False
    if filters.q:
        haystack = " ".join(
            [record.subject, record.statement, record.details, " ".join(record.tags), record.section or ""]
        ).lower()
        terms = _TOKEN_RE.findall(filters.q.lower())
        if not all(term in haystack for term in terms):
            return False
    return True


def search_records(
    records: list[MemoryRecord], filters: MemoryFilters, now_iso: str, today: date
) -> tuple[list[MemoryRecord], list[dict[str, object]]]:
    matched = [r for r in records if matches_filters(r, filters, now_iso, today)]
    query = filters.q.strip()
    if query:
        scored = [(search_score(r, query), r) for r in matched]
        scored = [(score, r) for score, r in scored if score > 0]
        scored.sort(key=lambda item: (-item[0], -item[1].confidence, item[1].id))
        return [r for _, r in scored], [{"id": r.id, "score": round(score, 3)} for score, r in scored]
    matched.sort(key=lambda r: (r.updated, r.id), reverse=True)
    return matched, []


def is_stale_flag(record: MemoryRecord, now_iso: str, today: date) -> bool:
    return record.status == Status.ACTIVE and is_stale(record, now_iso, today)


def is_expired_flag(record: MemoryRecord, today: date) -> bool:
    return is_expired(record, today)


def normalize_enum_values() -> tuple[list[str], list[str]]:
    return [s.value for s in Status], [s.value for s in Sensitivity] + [s.value for s in Source]
