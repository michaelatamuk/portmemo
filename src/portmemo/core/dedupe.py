"""Deterministic duplicate scoring and merge previews. Nothing merges without a human."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from portmemo.core.models import SENSITIVITY_RANK, MemoryRecord, Sensitivity, Status

_TOKEN_RE = re.compile(r"[a-z0-9]{2,}")
DUPLICATE_THRESHOLD = 0.72


def normalized_statement(statement: str) -> str:
    return " ".join(_TOKEN_RE.findall(statement.lower()))


def tokens(statement: str) -> set[str]:
    return set(_TOKEN_RE.findall(statement.lower()))


def similarity(left: str, right: str) -> float:
    if not left.strip() or not right.strip():
        return 0.0
    if normalized_statement(left) == normalized_statement(right):
        return 1.0
    a, b = tokens(left), tokens(right)
    if not a or not b:
        return 0.0
    return round(len(a & b) / len(a | b), 4)


def find_duplicate_pairs(records: list[MemoryRecord]) -> list[dict[str, object]]:
    active = sorted((r for r in records if r.status == Status.ACTIVE), key=lambda r: r.id)
    pairs: list[dict[str, object]] = []
    for i, left in enumerate(active):
        for right in active[i + 1 :]:
            score = similarity(left.statement, right.statement)
            if score >= DUPLICATE_THRESHOLD:
                pairs.append(
                    {
                        "left_id": left.id,
                        "right_id": right.id,
                        "score": score,
                        "kind": "exact" if score == 1.0 else "similar",
                        "left": left.model_dump(mode="json"),
                        "right": right.model_dump(mode="json"),
                    }
                )
    pairs.sort(key=lambda p: (-float(str(p["score"])), str(p["left_id"]), str(p["right_id"])))
    return pairs


@dataclass
class MergeDraft:
    statement: str
    details: str
    tags: list[str]
    scope: str
    sensitivity: Sensitivity
    evidence: str
    confidence: float
    last_confirmed: str
    supersedes: list[str]
    requires_scope_choice: bool = False
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def _combine_evidence(primary: MemoryRecord, duplicates: list[MemoryRecord]) -> str:
    lines: list[str] = []
    seen: set[str] = set()
    for record in [primary, *duplicates]:
        for raw in record.evidence.split("\n"):
            cleaned = raw.strip()
            if cleaned and cleaned not in seen:
                seen.add(cleaned)
                lines.append(cleaned)
                if len("\n".join(lines)) > 4000:
                    return "\n".join(lines)[:4000]
    return "\n".join(lines)


def merge_draft(
    primary: MemoryRecord,
    duplicates: list[MemoryRecord],
    *,
    statement: str | None = None,
    details: str | None = None,
    tags: list[str] | None = None,
    scope: str | None = None,
    sensitivity: Sensitivity | None = None,
) -> MergeDraft:
    """Compute the merged record and enforce privacy escalation and field limits."""
    inputs = [primary, *duplicates]
    max_sens = max((r.sensitivity for r in inputs), key=lambda s: SENSITIVITY_RANK[s])
    scopes = sorted({r.scope for r in inputs})
    errors: list[str] = []
    warnings: list[str] = []
    final_sens = sensitivity or max_sens
    if SENSITIVITY_RANK[final_sens] < SENSITIVITY_RANK[max_sens]:
        errors.append("Merged sensitivity cannot be lower than the most sensitive input.")
    if len(scopes) > 1:
        if scope is None:
            errors.append("Inputs use different scopes; choose the merged scope explicitly.")
        elif scope not in scopes:
            warnings.append("The merged scope differs from every input scope; confirm this choice.")
    final_scope = scope or scopes[0]
    union_tags: list[str] = []
    for record in inputs:
        for tag in record.tags:
            if tag not in union_tags:
                union_tags.append(tag)
    requested_tags = list(dict.fromkeys(tags)) if tags is not None else union_tags
    if len(requested_tags) > 20:
        errors.append("Merged tags exceed the 20-tag limit; select at most 20.")
    evidence = _combine_evidence(primary, duplicates)
    supersedes: list[str] = []
    for record in inputs:
        for item in record.supersedes:
            if item not in supersedes:
                supersedes.append(item)
    for dup in duplicates:
        if dup.id not in supersedes:
            supersedes.append(dup.id)
    final_statement = (statement if statement is not None else primary.statement).strip()
    final_details = (details if details is not None else primary.details).strip()
    if len(final_statement) > 600:
        errors.append("Statement exceeds 600 characters.")
    if len(final_details) > 8000:
        errors.append("Details exceed 8000 characters.")
    if len(evidence) > 4000:
        # _combine_evidence truncates at 4000; the caller should know evidence was clipped.
        if sum(len(r.evidence) for r in inputs) > 4000:
            errors.append("Combined evidence exceeds 4000 characters; edit or forget separately.")
    return MergeDraft(
        statement=final_statement,
        details=final_details,
        tags=requested_tags,
        scope=final_scope,
        sensitivity=final_sens,
        evidence=evidence,
        confidence=max(r.confidence for r in inputs),
        last_confirmed=max(r.last_confirmed for r in inputs),
        supersedes=supersedes,
        requires_scope_choice=len(scopes) > 1,
        warnings=warnings,
        errors=errors,
    )
