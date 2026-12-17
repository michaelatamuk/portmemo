"""Best-effort secret detection and redaction.

This is a deterministic safety net, not a guarantee: it catches common password assignments,
API tokens, private keys, Luhn-valid payment cards and US SSNs. Docs describe it as best-effort.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

CATEGORIES = ("private_key", "api_token", "password", "payment_card", "government_id")

# (category, regex, group index holding the secret span)
_PATTERNS: tuple[tuple[str, re.Pattern[str], int], ...] = (
    (
        "private_key",
        re.compile(
            r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----",
            re.DOTALL,
        ),
        0,
    ),
    (
        "api_token",
        re.compile(
            r"\b(?:"
            r"sk-(?:proj-|live-|test-)?[A-Za-z0-9_-]{16,}"
            r"|gh[pousr]_[A-Za-z0-9]{20,}"
            r"|github_pat_[A-Za-z0-9_]{20,}"
            r"|xox[baprs]-[A-Za-z0-9-]{10,}"
            r"|AKIA[0-9A-Z]{16}"
            r"|AIza[0-9A-Za-z_-]{30,}"
            r")\b",
        ),
        0,
    ),
    ("api_token", re.compile(r"(?i)\bBearer\s+([A-Za-z0-9._~+/=-]{16,})"), 1),
    (
        "password",
        re.compile(r"(?i)\b(?:password|passcode|passwd|pwd)\s*(?:is|[:=])\s*([^\s,;]+)"),
        1,
    ),
    (
        "api_token",
        re.compile(
            r"(?i)\b(?:api[_-]?key|secret[_-]?key|access[_-]?token)\s*(?:is|[:=])\s*([A-Za-z0-9._~+/=-]{12,})"
        ),
        1,
    ),
    ("government_id", re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), 0),
)

_CARD_RE = re.compile(r"(?<![\d-])(?:\d[ -]?){12,18}\d(?![\d-])")
_LUHN_RE = re.compile(r"[ -]")


@dataclass(frozen=True)
class SecretFinding:
    category: str
    start: int
    end: int


def luhn_valid(digits: str) -> bool:
    if not digits.isdigit() or not (13 <= len(digits) <= 19):
        return False
    total = 0
    parity = len(digits) % 2
    for index, char in enumerate(digits):
        value = int(char)
        if index % 2 == parity:
            value *= 2
            if value > 9:
                value -= 9
        total += value
    return total % 10 == 0


def scan(text: str) -> list[SecretFinding]:
    """Return non-overlapping findings sorted by position."""
    if not text:
        return []
    raw: list[tuple[int, int, str]] = []
    for category, pattern, group in _PATTERNS:
        for match in pattern.finditer(text):
            start, end = match.span(group)
            if end > start:
                raw.append((start, end, category))
    for match in _CARD_RE.finditer(text):
        digits = _LUHN_RE.sub("", match.group(0))
        if luhn_valid(digits):
            raw.append((match.start(), match.end(), "payment_card"))
    # Earliest start wins; on ties keep the longest span. Then drop overlaps.
    raw.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    chosen: list[tuple[int, int, str]] = []
    last_end = -1
    for start, end, category in raw:
        if start < last_end:
            continue
        chosen.append((start, end, category))
        last_end = end
    return [SecretFinding(category=c, start=s, end=e) for s, e, c in chosen]


def category_counts(findings: list[SecretFinding]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for finding in findings:
        counts[finding.category] = counts.get(finding.category, 0) + 1
    return dict(sorted(counts.items()))


def redact(text: str) -> tuple[str, list[SecretFinding]]:
    """Replace each secret span with [REDACTED: <category>]."""
    findings = scan(text)
    if not findings:
        return text, []
    parts: list[str] = []
    cursor = 0
    for finding in findings:
        parts.append(text[cursor : finding.start])
        parts.append(f"[REDACTED: {finding.category.replace('_', ' ')}]")
        cursor = finding.end
    parts.append(text[cursor:])
    return "".join(parts), findings


def categories_only(text: str) -> list[str]:
    """Sorted unique categories present in text (never returns matched values)."""
    return sorted({f.category for f in scan(text)})


REDACTED_MARKER = "[REDACTED:"
