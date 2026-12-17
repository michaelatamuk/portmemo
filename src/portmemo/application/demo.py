"""Clearly fictional demo transfer for first-run exploration (Maya)."""

from __future__ import annotations

import hashlib
from typing import Any

from portmemo.application.context import AppContext
from portmemo.core.ids import new_id
from portmemo.core.models import (
    Assistant,
    Destination,
    Kind,
    MemoryRecord,
    PackType,
    SavedPack,
    Sensitivity,
    Source,
    Status,
    Transfer,
    TransferStatus,
)
from portmemo.core.packs import PackRequest, compose_pack
from portmemo.core.snapshot import parse_snapshot
from portmemo.store.coordinator import Session

DEMO_SNAPSHOT = """## Identity
- The user is Maya Chen, a product strategy lead based in Lisbon.
- The user speaks English and Portuguese and works across CET and US Eastern time.

## Profession & work
- The user is Head of Product Strategy at Northstar Labs, a climate analytics startup.
- The user leads a team of four product managers and owns annual planning and pricing strategy.
- The user's compensation includes a bonus tied to retention targets. (inferred)

## Communication preferences
- The user prefers concise answers with the recommendation first and the reasoning second.
- The user dislikes preamble, filler and being asked to confirm things already stated.

## Recurring people
- Sam is the user's partner and a landscape architect in Porto.
- Priya is the user's closest colleague and owns the data platform roadmap at Northstar Labs.

## Health & dietary
- The user is vegetarian and allergic to shellfish.
- The user avoids caffeine after 2 pm because of sleep sensitivity.

## Interests & hobbies
- The user enjoys trail running, ceramic pottery and science-fiction novels.

## Ongoing projects
- Atlas is the user's pricing and packaging redesign for Northstar Labs, targeting a Q2 launch.
- The user is planning a four-week sabbatical in September and wants a handover plan.

## Working style & values
- The user decides quickly from written options with explicit trade-offs and a clear recommendation.
- The user values direct feedback and dislikes surprises in meetings.

## Tools & environment
- The user works on a MacBook Air with Notion, Figma, Linear and Google Workspace.

## Anything else durable
- The user prefers written summaries after every decision meeting.
- Budget discussions are sensitive and should stay out of general brainstorms. (inferred)
"""

_ROWS: list[tuple[str, Kind, str, str, list[str], str, Sensitivity, bool]] = [
    ("Identity", Kind.FACT, "Identity", "Maya Chen is a product strategy lead based in Lisbon.", ["identity"], "personal", Sensitivity.NORMAL, False),
    ("Identity", Kind.FACT, "Languages", "Maya speaks English and Portuguese and works across CET and US Eastern time.", ["identity"], "personal", Sensitivity.NORMAL, False),
    ("Profession & work", Kind.FACT, "Role", "Maya is Head of Product Strategy at Northstar Labs, a climate analytics startup.", ["work", "role"], "work", Sensitivity.NORMAL, False),
    ("Profession & work", Kind.FACT, "Team", "Maya leads four product managers and owns annual planning and pricing strategy.", ["work"], "work", Sensitivity.NORMAL, False),
    ("Profession & work", Kind.FACT, "Compensation", "Maya's compensation includes a bonus tied to retention targets.", ["work", "compensation"], "work", Sensitivity.SENSITIVE, True),
    ("Communication preferences", Kind.PREFERENCE, "Answer shape", "Maya prefers concise answers with the recommendation first and the reasoning second.", ["communication"], "personal", Sensitivity.NORMAL, False),
    ("Communication preferences", Kind.PREFERENCE, "What to avoid", "Maya dislikes preamble, filler and being asked to confirm things she already stated.", ["communication"], "personal", Sensitivity.NORMAL, False),
    ("Recurring people", Kind.PERSON, "Sam", "Sam is Maya's partner and a landscape architect in Porto.", ["people"], "personal", Sensitivity.NORMAL, False),
    ("Recurring people", Kind.PERSON, "Priya", "Priya is Maya's closest colleague and owns the data platform roadmap at Northstar Labs.", ["people", "work"], "work", Sensitivity.NORMAL, False),
    ("Health & dietary", Kind.FACT, "Dietary needs", "Maya is vegetarian and allergic to shellfish.", ["health"], "personal", Sensitivity.SENSITIVE, False),
    ("Health & dietary", Kind.ROUTINE, "Caffeine", "Maya avoids caffeine after 2 pm because of sleep sensitivity.", ["health", "routine"], "personal", Sensitivity.SENSITIVE, False),
    ("Interests & hobbies", Kind.PREFERENCE, "Hobbies", "Maya enjoys trail running, ceramic pottery and science-fiction novels.", ["interests"], "personal", Sensitivity.NORMAL, False),
    ("Ongoing projects", Kind.PROJECT, "Atlas", "Atlas is Maya's pricing and packaging redesign for Northstar Labs, targeting a Q2 launch.", ["work", "project", "pricing"], "project:atlas", Sensitivity.NORMAL, False),
    ("Ongoing projects", Kind.GOAL, "Sabbatical", "Maya is planning a four-week sabbatical in September and wants a handover plan.", ["personal", "goal"], "personal", Sensitivity.NORMAL, False),
    ("Working style & values", Kind.STYLE, "Decision style", "Maya decides quickly from written options with explicit trade-offs and a clear recommendation.", ["style"], "work", Sensitivity.NORMAL, False),
    ("Working style & values", Kind.STYLE, "Feedback", "Maya values direct feedback and dislikes surprises in meetings.", ["style", "feedback"], "work", Sensitivity.NORMAL, False),
    ("Working style & values", Kind.BOUNDARY, "Budget talk", "Budget discussions are sensitive and should stay out of general brainstorms.", ["boundary", "finance"], "work", Sensitivity.PRIVATE, True),
    ("Tools & environment", Kind.PREFERENCE, "Work tools", "Maya works on a MacBook Air with Notion, Figma, Linear and Google Workspace.", ["tools"], "work", Sensitivity.NORMAL, False),
    ("Anything else durable", Kind.PREFERENCE, "Follow-ups", "Maya prefers written summaries after every decision meeting.", ["work", "communication"], "work", Sensitivity.NORMAL, False),
]


def seed_demo(session: Session, ctx: AppContext) -> None:
    now = ctx.now_iso()
    parsed = parse_snapshot(DEMO_SNAPSHOT)
    candidates = [c for c in parsed.candidates if not c.secret_findings]
    items: list[MemoryRecord] = []
    for section, kind, subject, statement, tags, scope, sensitivity, inferred in _ROWS:
        matching = next((c for c in candidates if c.section == section and c.statement == statement), None)
        items.append(
            MemoryRecord(
                id=new_id("mem"),
                kind=kind,
                subject=subject,
                statement=statement,
                tags=tags,
                scope=scope,
                sensitivity=sensitivity,
                status=Status.ACTIVE,
                source=Source.INFERRED if inferred else Source.ASSISTANT,
                evidence=matching.evidence if matching else statement,
                confidence=0.55 if inferred else 0.85,
                created=now,
                updated=now,
                last_confirmed=now,
                section=section,
            )
        )
    request = PackRequest(destination=Destination.CLAUDE, purpose="New work project", pack_type=PackType.WORK, budget_value=1200)
    composed = compose_pack(items, request, now, today=ctx.today(), principal=None)
    pack = SavedPack(
        id=new_id("pack"),
        destination=request.destination,
        purpose=request.purpose,
        pack_type=request.pack_type,
        budget_mode=request.budget_mode,
        budget_value=request.budget_value,
        selected_record_ids=composed.included_record_ids,
        auto_record_ids=composed.auto_record_ids,
        manual_record_ids=composed.manual_record_ids,
        excluded_ids=[e.id for e in composed.excluded],
        content=composed.content,
        content_hash=hashlib.sha256(composed.content.encode("utf-8")).hexdigest(),
        estimated_tokens=composed.estimated_tokens,
        character_count=composed.character_count,
        generated_at=now,
        source="web",
    )
    transfer = Transfer(
        id=new_id("tr"),
        title="Demo transfer — ChatGPT → Claude (fictional Maya)",
        source_assistant=Assistant.CHATGPT,
        raw_markdown=parsed.sanitized_markdown,
        status=TransferStatus.BUILT,
        items=items,
        packs=[pack],
        created_at=now,
        updated_at=now,
        built_at=now,
        demo=True,
    )
    session.save_transfer(transfer)
    session.add_audit("demo.seeded", "system", {"demo": True, "transfer_id": transfer.id, "items": len(items), "packs": 1})
