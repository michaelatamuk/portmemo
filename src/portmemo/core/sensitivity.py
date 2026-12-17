"""Deterministic, escalate-only sensitivity hints for imported candidates.

Hints can raise a candidate from normal to sensitive, never to private. The user always sees
the reason and can edit the final classification.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

HINT_PATTERNS: dict[str, re.Pattern[str]] = {
    "compensation or equity": re.compile(
        r"(?i)\b(salary|compensation|equity|stock options?|bonus|annual pay|pay raise|day rate)\b"
    ),
    "medical or health": re.compile(
        r"(?i)\b(diagnos(?:is|ed)|medication|prescription|therapy|therapist|chronic|allerg(?:y|ies)|"
        r"disabilit(?:y|ies)|mental health|blood pressure|pregnan(?:t|cy))\b"
    ),
    "financial": re.compile(
        r"(?i)\b(bank account|credit card|mortgage|loan|debt|net worth|savings|iban|routing number)\b"
    ),
    "immigration status": re.compile(r"(?i)\b(visa|green card|work permit|immigration status|citizenship)\b"),
    "home address": re.compile(r"(?i)\b(home address|live at|street address|postal code|zip code)\b"),
}


@dataclass(frozen=True)
class SensitivityHint:
    sensitive: bool
    reasons: list[str]


def sensitivity_hint(text: str, section: str | None = None) -> SensitivityHint:
    reasons: list[str] = []
    if section == "Health & dietary":
        reasons.append("health & dietary section")
    for label, pattern in HINT_PATTERNS.items():
        if label == "medical or health" and any("health" in reason for reason in reasons):
            continue
        if pattern.search(text):
            reasons.append(label)
    return SensitivityHint(sensitive=bool(reasons), reasons=reasons)
