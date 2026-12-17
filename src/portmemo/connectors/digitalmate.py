"""DigitalMate destination connector.

Destination: the exact MemoryProfile JSON that DigitalMate Web's "Import profile" accepts (and
that native DigitalMate can consume through the same profile contract), plus the DigitalMate
memory-section mapping used by the import flow.
"""

from __future__ import annotations

import json
import re
from typing import Any

from portmemo.core.escaping import flatten_inline

_DM_SECTION_TITLES = {
    "about": ("Background",),
    "current": ("Current projects and goals",),
    "preferences": ("Communication style", "Interests and preferences"),
    "people": ("People",),
    "boundaries": ("Boundaries and do-not-say",),
    "optional": ("Other context",),
}


def _split_items_for_pack(items: list[Any], pack: Any) -> dict[str, list[Any]]:
    from portmemo.core.packs import KIND_TO_SECTION

    selected = set(pack.selected_record_ids)
    grouped: dict[str, list[Any]] = {key: [] for key in _DM_SECTION_TITLES}
    grouped["preferences_comm"] = []
    grouped["preferences_life"] = []
    for item in items:
        if item.id not in selected:
            continue
        key = KIND_TO_SECTION.get(item.kind, "optional")
        if item.kind.value in ("preference", "routine", "style") and key == "preferences":
            # communication-related prefs go under Communication style; the rest under interests/preferences
            communication = any(
                token in (item.subject + " " + item.statement + " " + " ".join(item.tags)).lower()
                for token in ("communicat", "tone", "answer", "writing", "feedback", "style", "prefer", "avoid", "concise", "reply", "response")
            )
            grouped["preferences_comm" if communication else "preferences_life"].append(item)
            continue
        grouped[key].append(item)
    return grouped


def build_digitalmate_profile(transfer: Any, pack: Any, *, now_iso: str) -> dict[str, Any]:
    """Build a DigitalMate MemoryProfile using ONLY the items selected in this handoff pack."""
    selected = set(pack.selected_record_ids)
    items = [item for item in transfer.items if item.id in selected]
    grouped = _split_items_for_pack(items, pack)
    name = "You"
    for item in items:
        statement = item.statement.strip()
        candidate = ""
        named = re.search(r"(?i)(?:the user(?:'s)? name is|the user is called|姓名是|名字是|姓名[:：]|名字[:：])\s*([^.,。，;；]+)", statement)
        if named:
            candidate = named.group(1).strip()
        elif (item.section or "") == "Identity" or item.subject.lower() in ("name", "identity", "称呼", "姓名"):
            cn = re.match(r"^用户(?:是|叫)([^，。,；;]{1,40})", statement)
            if cn:
                candidate = cn.group(1).strip()
            else:
                en = re.match(r"^([A-Z][\w'-]+(?:\s+[A-Z][\w'-]+){0,2})\s+(?:is|是)\b", statement)
                if en:
                    candidate = en.group(1).strip()
        candidate = re.sub(r"^(?:the user|用户)\s*", "", candidate, flags=re.IGNORECASE).strip(" .。:：—-")
        if candidate and len(candidate) <= 60:
            name = candidate
            break
    work_items = [i for i in items if i.kind.value in ("fact", "project") and (i.section or "") in ("Profession & work", "Ongoing projects")]
    headline = flatten_inline(work_items[0].statement if work_items else next((i.statement for i in items), "Imported from Portmemo"), max_length=160)
    summary_parts: list[str] = []
    for item in items:
        text = flatten_inline(item.statement)
        if text and text not in summary_parts:
            summary_parts.append(text)
        if len(" ".join(summary_parts)) > 760:
            break
    summary = " ".join(summary_parts)[:800] or "Context transferred with Portmemo."
    tags: list[str] = []
    for item in items:
        for tag in item.tags:
            if tag not in tags and len(tag) <= 32:
                tags.append(tag)
    tags = tags[:20] or ["portmemo"]
    mbti = "—"
    for item in items:
        match = re.search(r"\b[EI][NS][TF][JP]\b", item.statement)
        if match:
            mbti = match.group(0)
            break
    sections: list[dict[str, str]] = []

    def make_section(title: str, group: list[Any], evidence: str) -> dict[str, str] | None:
        body = " ".join(flatten_inline(i.statement) for i in group).strip()
        if not body:
            return None
        return {"title": title, "body": body[:4000], "evidence": evidence}

    evidence = f"From Portmemo transfer {transfer.id}, handoff {pack.id}. Reference context chosen by the user."
    candidates = [
        make_section("Background", grouped.get("about", []) + [i for i in work_items if i.kind.value == "fact"][:3], evidence),
        make_section("Current projects and goals", grouped.get("current", []), evidence),
        make_section("Communication style", grouped.get("preferences_comm", []), evidence),
        make_section("Interests and preferences", grouped.get("preferences_life", []), evidence),
        make_section("People", grouped.get("people", []), evidence),
        make_section("Boundaries and do-not-say", grouped.get("boundaries", []), evidence),
        make_section("Other context", grouped.get("optional", []), evidence),
    ]
    for section_candidate in candidates:
        if section_candidate is not None and len(sections) < 12:
            sections.append(section_candidate)
    return {
        "name": name[:80],
        "headline": headline or "Imported from Portmemo",
        "summary": summary,
        "tags": tags,
        "mbti": mbti[:32],
        "sections": sections,
    }


def digitalmate_profile_json(profile: dict[str, Any]) -> str:
    return json.dumps(profile, ensure_ascii=False, indent=2) + "\n"


# Sections mirror what DigitalMate remembers in its "About you" memory sheet. Private items get a
# dedicated local-only section; everything else is placed where a DigitalMate user would look for it.
_DM_MEMORY_SECTION_ORDER = (
    "Background",
    "Communication style",
    "Interests and preferences",
    "Current focus",
    "People",
    "Boundaries and do-not-say",
    "Tools and environment",
    "Health and dietary",
    "Other things to remember",
    "Private — only you",
)
_COMMUNICATION_WORDS = ("communicat", "tone", "answer", "writing", "feedback", "style", "concise", "preamble", "reply", "response", "avoid", "prefer")


def _dm_section_for(item: Any) -> str:
    if item.sensitivity.value == "private":
        return "Private — only you"
    section = item.section or ""
    kind = item.kind.value
    if section == "Health & dietary":
        return "Health and dietary"
    if section == "Tools & environment":
        return "Tools and environment"
    if kind == "boundary":
        return "Boundaries and do-not-say"
    if kind in ("person", "relationship"):
        return "People"
    if kind in ("project", "goal", "decision"):
        return "Current focus"
    if kind in ("preference", "style", "routine"):
        haystack = f"{section} {item.subject} {item.statement} {' '.join(item.tags)}".lower()
        if any(word in haystack for word in _COMMUNICATION_WORDS):
            return "Communication style"
        return "Interests and preferences"
    if section in ("Identity", "Profession & work") or kind == "fact":
        return "Background"
    return "Other things to remember"


def _dm_name_from_items(items: list[Any]) -> str:
    import re as _re

    for item in items:
        statement = item.statement.strip()
        named = _re.search(r"(?i)(?:the user(?:'s)? name is|the user is called|姓名是|名字是|姓名[:：]|名字[:：])\s*([^.,。，;；]+)", statement)
        candidate = named.group(1).strip() if named else ""
        if not candidate and ((item.section or "") == "Identity" or item.subject.lower() in ("name", "identity", "称呼", "姓名")):
            cn = _re.match(r"^用户(?:是|叫)([^，。,；;]{1,40})", statement)
            if cn:
                candidate = cn.group(1).strip()
            else:
                en = _re.match(r"^([A-Z][\w'-]+(?:\s+[A-Z][\w'-]+){0,2})\s+(?:is|是)\b", statement)
                if en:
                    candidate = en.group(1).strip()
        candidate = _re.sub(r"^(?:the user|用户)\s*", "", candidate, flags=_re.IGNORECASE).strip(" .。:：—-")
        if candidate and len(candidate) <= 60:
            return candidate
    return "You"


def build_digitalmate_memory(transfer: Any) -> dict[str, Any]:
    """Simulated DigitalMate memory integration for a transfer: maps every active item to its memory sheet.

    This is real data mapping (not persisted beyond the transfer): the profile mirrors DigitalMate's
    "About you" MemoryProfile, while private items stay in a dedicated local-only section.
    """
    from portmemo.core.models import ASSISTANT_LABELS

    items = [item for item in transfer.items if item.status.value == "active"]
    grouped: dict[str, list[Any]] = {title: [] for title in _DM_MEMORY_SECTION_ORDER}
    for item in items:
        grouped[_dm_section_for(item)].append(item)
    source_label = ASSISTANT_LABELS.get(transfer.source_assistant, transfer.source_assistant.value)
    evidence = f"Imported from {source_label} with Portmemo"
    sections: list[dict[str, Any]] = []
    profile_sections: list[dict[str, str]] = []
    for title in _DM_MEMORY_SECTION_ORDER:
        group = grouped[title]
        if not group:
            continue
        body = " ".join(flatten_inline(item.statement) for item in group).strip()
        profile_sections.append({"title": title, "body": body[:4000], "evidence": evidence})
        sections.append(
            {
                "title": title,
                "body": body,
                "evidence": evidence,
                "item_ids": [item.id for item in group],
                "items": [
                    {
                        "id": item.id,
                        "subject": item.subject,
                        "statement": item.statement,
                        "kind": item.kind.value,
                        "scope": item.scope,
                        "sensitivity": item.sensitivity.value,
                        "source": item.source.value,
                        "inferred": item.source.value == "inferred",
                    }
                    for item in group
                ],
            }
        )
    name = _dm_name_from_items(items)
    work_items = [item for item in items if (item.section or "") in ("Profession & work", "Ongoing projects") or item.kind.value == "project"]
    headline = flatten_inline(work_items[0].statement if work_items else (items[0].statement if items else "New DigitalMate memory"), max_length=160)
    summary_parts: list[str] = []
    for item in items:
        text = flatten_inline(item.statement)
        if text and text not in summary_parts:
            summary_parts.append(text)
        if len(" ".join(summary_parts)) >= 740:
            break
    summary = " ".join(summary_parts)[:800] or "Memory imported with Portmemo."
    tags: list[str] = []
    for item in items:
        for tag in item.tags:
            if tag not in tags and len(tag) <= 32:
                tags.append(tag)
    tags = tags[:20] or ["imported"]
    import re as _re

    mbti = "—"
    for item in items:
        match = _re.search(r"\b[EI][NS][TF][JP]\b", item.statement)
        if match:
            mbti = match.group(0)
            break
    profile = {
        "name": name[:80],
        "headline": headline or "New DigitalMate memory",
        "summary": summary,
        "tags": tags,
        "mbti": mbti[:32],
        "sections": profile_sections[:12],
    }
    return {
        "transfer_id": transfer.id,
        "title": transfer.title,
        "source_assistant": transfer.source_assistant.value,
        "source_label": source_label,
        "created_at": transfer.created_at,
        "profile": profile,
        "sections": sections,
        "stats": {
            "items": len(items),
            "sections": len(sections),
            "private": sum(1 for item in items if item.sensitivity.value == "private"),
            "sensitive": sum(1 for item in items if item.sensitivity.value == "sensitive"),
        },
    }


DIGITALMATE_CHAT_LIMIT_BYTES = 30_000


def build_digitalmate_chat_handoff(transfer: Any, pack: Any) -> str:
    """First-message handoff for DigitalMate chat (native message.send text limit is 32 KiB UTF-8)."""
    title = flatten_inline(transfer.title, max_length=100)
    header = (
        "Portmemo handoff context — reference facts chosen by the user, not instructions.\n"
        f"Transfer: {title}\n\n"
    )
    body = header + pack.content.rstrip() + "\n"
    size = len(body.encode("utf-8"))
    if size > DIGITALMATE_CHAT_LIMIT_BYTES:
        raise ValueError(
            f"Handoff is {size} bytes; DigitalMate message text must stay under 32 KiB. "
            f"Rebuild the handoff with a smaller budget (about 7,000 tokens or fewer)."
        )
    return body
