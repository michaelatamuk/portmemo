"""Deterministic Markdown (and optional JSON) snapshot parser -> candidate memories."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from portmemo.core.escaping import flatten_inline
from portmemo.core.ids import normalize_tags
from portmemo.core.models import Kind, MemoryInput, Sensitivity, Source
from portmemo.core.secrets import REDACTED_MARKER, category_counts, redact
from portmemo.core.sensitivity import sensitivity_hint

CANONICAL_SECTIONS: tuple[str, ...] = (
    "Identity",
    "Profession & work",
    "Communication preferences",
    "Recurring people",
    "Health & dietary",
    "Interests & hobbies",
    "Ongoing projects",
    "Working style & values",
    "Tools & environment",
    "Anything else durable",
)

SECTION_META: dict[str, tuple[Kind, str, str, str]] = {
    # section -> (kind, scope, tag, pack section key)
    "Identity": (Kind.FACT, "personal", "identity", "about"),
    "Profession & work": (Kind.FACT, "work", "work", "about"),
    "Communication preferences": (Kind.PREFERENCE, "personal", "communication", "preferences"),
    "Recurring people": (Kind.PERSON, "personal", "people", "people"),
    "Health & dietary": (Kind.FACT, "personal", "health", "about"),
    "Interests & hobbies": (Kind.PREFERENCE, "personal", "interests", "preferences"),
    "Ongoing projects": (Kind.PROJECT, "work", "projects", "current"),
    "Working style & values": (Kind.STYLE, "personal", "style", "preferences"),
    "Tools & environment": (Kind.PREFERENCE, "personal", "tools", "preferences"),
    "Anything else durable": (Kind.FACT, "personal", "durable", "about"),
}


def normalize_heading(raw: str) -> str:
    text = raw.strip()
    text = re.sub(r"^#{1,6}\s*", "", text)
    text = re.sub(r"^(\*\*|__)(.*?)\1$", r"\2", text.strip())
    text = re.sub(r"^\d+[.)]\s*", "", text)
    text = text.strip().strip("*_` ").rstrip(":").strip()
    text = re.sub(r"\s+", " ", text).lower()
    text = re.sub(r"\s+(?:and|&)\s+", " & ", text)
    return text


_CANONICAL_BY_NORM = {normalize_heading(name): name for name in CANONICAL_SECTIONS}
# Chinese assistant outputs (Doubao, Kimi, Qwen, Yuanbao, Wenxin, Zhipu, Spark, Xiaoyi) often
# translate section headings. Map common variants to the same canonical sections.
_CN_ALIASES: dict[str, str] = {
    "身份": "Identity",
    "基本信息": "Identity",
    "个人身份": "Identity",
    "职业与工作": "Profession & work",
    "工作与职业": "Profession & work",
    "职业和工作": "Profession & work",
    "沟通偏好": "Communication preferences",
    "交流偏好": "Communication preferences",
    "沟通与交流偏好": "Communication preferences",
    "重要联系人": "Recurring people",
    "经常提到的人": "Recurring people",
    "常见联系人": "Recurring people",
    "健康与饮食": "Health & dietary",
    "健康与饮食习惯": "Health & dietary",
    "兴趣与爱好": "Interests & hobbies",
    "兴趣爱好": "Interests & hobbies",
    "正在进行的项目": "Ongoing projects",
    "当前项目": "Ongoing projects",
    "持续项目": "Ongoing projects",
    "工作风格与价值观": "Working style & values",
    "工作方式与价值观": "Working style & values",
    "工具与环境": "Tools & environment",
    "常用工具与环境": "Tools & environment",
    "其他长期信息": "Anything else durable",
    "其他持久信息": "Anything else durable",
    "其他重要信息": "Anything else durable",
}
for _cn, _canonical in _CN_ALIASES.items():
    _CANONICAL_BY_NORM[normalize_heading(_cn)] = _canonical


class Candidate(BaseModel):
    """A proposed memory. Never persisted as a memory until the user accepts it."""

    key: str
    section: str
    section_known: bool = True
    kind: Kind = Kind.FACT
    subject: str
    statement: str
    details: str = ""
    tags: list[str] = Field(default_factory=list)
    scope: str = "personal"
    sensitivity: Sensitivity = Sensitivity.NORMAL
    sensitivity_reason: str = ""
    inferred: bool = False
    needs_review: bool = False
    default_checked: bool = True
    confidence: float = 0.85
    evidence: str = ""
    validation_errors: list[str] = Field(default_factory=list)
    secret_findings: list[str] = Field(default_factory=list)


class ParseWarning(BaseModel):
    code: str
    message: str
    section: str | None = None


class SectionSummary(BaseModel):
    name: str
    known: bool = True
    bullets: int = 0
    inferred: int = 0
    candidates: int = 0


class ParseResult(BaseModel):
    candidates: list[Candidate] = Field(default_factory=list)
    warnings: list[ParseWarning] = Field(default_factory=list)
    sanitized_markdown: str = ""
    secret_counts: dict[str, int] = Field(default_factory=dict)
    sections: list[SectionSummary] = Field(default_factory=list)
    stats: dict[str, int] = Field(default_factory=dict)


@dataclass
class _Builder:
    section: str
    section_known: bool
    parts: list[str] = field(default_factory=list)
    raw_lines: list[str] = field(default_factory=list)
    evidence_extra: list[str] = field(default_factory=list)
    saw_blank: bool = False
    nested_bullet: bool = False


@dataclass
class _SectionState:
    name: str
    known: bool
    root_indent: int | None = None
    current: _Builder | None = None
    summaries: SectionSummary = field(default_factory=lambda: SectionSummary(name="", known=True))
    prose_count: int = 0
    bullet_count: int = 0


_ATX_RE = re.compile(r"^(#{1,4})\s+(.+?)\s*#*\s*$")
_BOLD_RE = re.compile(r"^\s*(\*\*|__)([^*_].{0,78}?)\1\s*:?\s*$")
_BULLET_RE = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")
_EVIDENCE_RE = re.compile(r"^(?:evidence|source)\s*:\s*(.+)$", re.IGNORECASE)
_INFERRED_RE = re.compile(r"(?:\s*[\(（](?:inferred|推断|推测)[\)）])\s*[.。]?\s*$", re.IGNORECASE)
_FENCE_RE = re.compile(r"^\s*(```+|~~~+)")
_MARKER_RE = re.compile(r"\[REDACTED: ([a-z ]+)\]")


def _strip_outer_fence(text: str) -> tuple[str, bool]:
    lines = text.split("\n")
    nonempty = [i for i, line in enumerate(lines) if line.strip()]
    if len(nonempty) < 2:
        return text, False
    first, last = nonempty[0], nonempty[-1]
    if _FENCE_RE.match(lines[first]) and lines[last].strip().startswith(("```", "~~~")):
        fence_lines = [i for i, line in enumerate(lines) if _FENCE_RE.match(line)]
        if len(fence_lines) == 2 and fence_lines[0] == first and fence_lines[1] == last:
            return "\n".join(lines[first + 1 : last]), True
    return text, False


def _derive_subject(statement: str) -> str:
    text = re.sub(
        r"^(?:the user|they|he|she|i)\s+(?:is|are|was|works as|worked as|has|have|likes|prefers|uses|wants|needs|speaks|lives|keeps|enjoys|avoids|asked|asked me)\b[\s,:-]*",
        "",
        statement,
        flags=re.IGNORECASE,
    ).strip()
    if not text:
        text = statement
    words = text.split()[:6]
    subject = " ".join(words).rstrip(".,;:!?")
    subject = subject[:48].strip()
    return subject or "Memory"


def _marker_categories(evidence: str) -> list[str]:
    cats = {m.group(1).replace(" ", "_") for m in _MARKER_RE.finditer(evidence)}
    return sorted(cats)


def _finalize(section: _SectionState, builder: _Builder) -> Candidate:
    raw_text = " ".join(part.strip() for part in builder.parts if part.strip())
    inferred = bool(_INFERRED_RE.search(raw_text))
    if inferred:
        raw_text = _INFERRED_RE.sub("", raw_text).strip()
    statement = flatten_inline(raw_text)
    if statement and statement[-1] != "." and builder.parts and builder.parts[-1].rstrip().endswith("."):
        statement += "."
    evidence = "\n".join(builder.raw_lines).strip()
    if builder.evidence_extra:
        for extra in builder.evidence_extra:
            evidence += f'\nEvidence: "{extra}"'
    if len(evidence) > 4000:
        evidence = evidence[:3999].rstrip() + "…"
    secret_cats = _marker_categories(evidence)
    secret_touched = bool(secret_cats) or REDACTED_MARKER in evidence
    validation: list[str] = []
    if not statement:
        validation.append("empty_statement")
    if len(statement) > 600:
        validation.append("statement_too_long")
    if len(evidence) > 4000:
        validation.append("evidence_too_long")
    if section.known:
        kind, scope, tag, _pack = SECTION_META[section.name]
        section_name = section.name
        section_known = True
        needs_review = False
    else:
        kind, scope, tag = Kind.FACT, "personal", "other"
        section_name = section.name
        section_known = False
        needs_review = True
    hint = sensitivity_hint(statement, section_name)
    reasons = list(hint.reasons)
    if secret_touched and "removed secret" not in reasons:
        reasons.append("removed secret")
    sensitivity = Sensitivity.SENSITIVE if reasons else Sensitivity.NORMAL
    confidence = 0.55 if inferred else 0.85
    if secret_touched:
        confidence = min(confidence, 0.7)
    default_checked = bool(
        section_known
        and not inferred
        and sensitivity == Sensitivity.NORMAL
        and not secret_touched
        and not validation
        and not needs_review
    )
    return Candidate(
        key="pending",
        section=section_name,
        section_known=section_known,
        kind=kind,
        subject=_derive_subject(statement),
        statement=statement,
        tags=normalize_tags([tag]),
        scope=scope,
        sensitivity=sensitivity,
        sensitivity_reason="; ".join(reasons),
        inferred=inferred,
        needs_review=needs_review or bool(validation),
        default_checked=default_checked,
        confidence=confidence,
        evidence=evidence,
        validation_errors=validation,
        secret_findings=secret_cats,
    )


def _finish_current(section: _SectionState, out: list[Candidate]) -> None:
    if section.current is not None:
        candidate = _finalize(section, section.current)
        section.summaries.candidates += 1
        if candidate.inferred:
            section.summaries.inferred += 1
        out.append(candidate)
        section.current = None
        section.summaries.bullets += 1


def _parse_markdown(text: str, warnings: list[ParseWarning]) -> tuple[list[Candidate], list[SectionSummary], bool]:
    body, _unwrapped = _strip_outer_fence(text)
    lines = body.split("\n")
    candidates: list[Candidate] = []
    summaries: list[SectionSummary] = []
    section: _SectionState | None = None
    preamble_seen = False
    in_fence = False
    fence_marker = ""
    truncated = False
    only_whitespace = not text.strip()

    for line in lines:
        stripped = line.strip()
        fence_match = _FENCE_RE.match(line)
        if in_fence:
            if stripped.startswith(fence_marker[:3]):
                in_fence = False
            continue
        if fence_match:
            in_fence = True
            fence_marker = fence_match.group(1)
            continue
        heading_text: str | None = None
        atx = _ATX_RE.match(stripped)
        bold = _BOLD_RE.match(line)
        if atx:
            heading_text = atx.group(2)
        elif bold and not _BULLET_RE.match(line):
            heading_text = bold.group(2)
        if heading_text is not None:
            norm = normalize_heading(heading_text)
            if norm:
                if section is not None:
                    _finish_current(section, candidates)
                    if section.prose_count:
                        warnings.append(
                            ParseWarning(
                                code="prose_ignored",
                                message=f"Ignored {section.prose_count} prose line(s) in this section; only bullets become memories.",
                                section=section.name,
                            )
                        )
                    summaries.append(section.summaries)
                canonical = _CANONICAL_BY_NORM.get(norm)
                if canonical:
                    section = _SectionState(name=canonical, known=True, summaries=SectionSummary(name=canonical, known=True))
                else:
                    display = flatten_inline(re.sub(r"^(\*\*|__)(.*?)\1$", r"\2", heading_text.strip()).rstrip(":"))[:120]
                    section = _SectionState(name=display, known=False, summaries=SectionSummary(name=display, known=False))
                    warnings.append(
                        ParseWarning(
                            code="unknown_section",
                            message="Unrecognized section; its bullets are offered for review as general facts.",
                            section=display,
                        )
                    )
                continue
        if section is None:
            if stripped and not preamble_seen:
                preamble_seen = True
                warnings.append(
                    ParseWarning(code="preamble_ignored", message="Text before the first section header was ignored.")
                )
            continue
        if not stripped:
            if section.current is not None:
                section.current.saw_blank = True
            continue
        bullet = _BULLET_RE.match(line)
        indent = len(line.expandtabs(4)) - len(line.expandtabs(4).lstrip(" "))
        if bullet:
            indent = len(bullet.group(1).expandtabs(4))
            bullet_text = bullet.group(3).strip()
            if section.root_indent is None:
                section.root_indent = indent
            is_root = indent <= section.root_indent + 1
            if not is_root and section.current is not None:
                section.current.parts.append(f"; {bullet_text}")
                section.current.raw_lines.append(line.rstrip())
                section.current.saw_blank = False
                section.current.nested_bullet = True
                continue
            if not is_root and section.current is None:
                section.root_indent = min(section.root_indent, indent)
                is_root = True
            _finish_current(section, candidates)
            section.current = _Builder(
                section=section.name,
                section_known=section.known,
                parts=[bullet_text],
                raw_lines=[stripped if not is_root else f"{bullet.group(2)} {bullet_text}"],
            )
            continue
        current = section.current
        if current is None:
            section.prose_count += 1
            continue
        if current.saw_blank and indent < 2:
            _finish_current(section, candidates)
            section.prose_count += 1
            continue
        evidence_match = _EVIDENCE_RE.match(stripped)
        if evidence_match:
            quote = evidence_match.group(1).strip().strip('"').strip("'").strip("“”").strip()
            if quote:
                current.evidence_extra.append(quote)
            current.saw_blank = False
            continue
        current.parts.append(stripped)
        current.raw_lines.append(stripped)
        current.saw_blank = False

    if in_fence:
        truncated = True
        warnings.append(
            ParseWarning(code="truncated_fence", message="The answer ended inside a code fence; later content was skipped.")
        )
    if section is not None:
        _finish_current(section, candidates)
        if section.prose_count:
            warnings.append(
                ParseWarning(
                    code="prose_ignored",
                    message=f"Ignored {section.prose_count} prose line(s) in this section; only bullets become memories.",
                    section=section.name,
                )
            )
        summaries.append(section.summaries)
        last_line = next((ln for ln in reversed(lines) if ln.strip()), "")
        is_bullet = bool(last_line.lstrip().startswith(("-", "*", "+")) or re.match(r"^\s*\d+[.)]\s", last_line))
        bullet_text = _INFERRED_RE.sub("", last_line.strip()).rstrip()
        # A complete final bullet is the normal shape of an answer; only flag one that clearly stops mid-sentence.
        if last_line and is_bullet and not re.search(r"[.!?。！？)\]）)]$", bullet_text):
            warnings.append(
                ParseWarning(code="trailing_bullet", message="The answer may be truncated: it ends with an unfinished bullet.")
            )
    if not only_whitespace and not candidates and not truncated:
        warnings.append(ParseWarning(code="no_candidates", message="No bullet candidates were found in this answer."))
    return candidates, summaries, truncated


def _candidate_from_json_section(section_name: str, item: Any) -> Candidate | None:
    if isinstance(item, dict):
        text = item.get("statement") or item.get("text") or ""
    else:
        text = str(item)
    text = flatten_inline(text)
    if not text:
        return None
    inferred = bool(_INFERRED_RE.search(text))
    if inferred:
        text = _INFERRED_RE.sub("", text).strip()
    canonical = _CANONICAL_BY_NORM.get(normalize_heading(section_name))
    if canonical:
        kind, scope, tag, _pack = SECTION_META[canonical]
        section, known = canonical, True
    else:
        kind, scope, tag, section, known = Kind.FACT, "personal", "other", section_name[:120], False
    hint = sensitivity_hint(text, section)
    sensitivity = Sensitivity.SENSITIVE if (hint.sensitive or "secret" in hint.reasons) else Sensitivity.NORMAL
    default_checked = known and not inferred and sensitivity == Sensitivity.NORMAL and len(text) <= 600
    validation = [] if len(text) <= 600 else ["statement_too_long"]
    return Candidate(
        key="pending",
        section=section,
        section_known=known,
        kind=kind,
        subject=_derive_subject(text),
        statement=text,
        tags=normalize_tags([tag]),
        scope=scope,
        sensitivity=sensitivity,
        sensitivity_reason="; ".join(hint.reasons),
        inferred=inferred,
        needs_review=not known or bool(validation),
        default_checked=default_checked,
        confidence=0.55 if inferred else 0.85,
        evidence=text,
        validation_errors=validation,
    )


def _parse_json(text: str, warnings: list[ParseWarning]) -> tuple[list[Candidate], list[SectionSummary]] | None:
    stripped = text.strip()
    if not stripped.startswith("{"):
        return None
    try:
        data = json.loads(stripped)
    except (json.JSONDecodeError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    candidates: list[Candidate] = []
    summaries: list[SectionSummary] = []
    if isinstance(data.get("sections"), dict):
        for section_name, items in data["sections"].items():
            if not isinstance(items, list):
                warnings.append(ParseWarning(code="json_section_skipped", message="A JSON section was not a list and was skipped."))
                continue
            summary = SectionSummary(name=str(section_name)[:120], known=normalize_heading(str(section_name)) in _CANONICAL_BY_NORM)
            for item in items:
                cand = _candidate_from_json_section(str(section_name), item)
                if cand is not None:
                    candidates.append(cand)
                    summary.candidates += 1
                    summary.bullets += 1
                    if cand.inferred:
                        summary.inferred += 1
            summaries.append(summary)
        return candidates, summaries
    if isinstance(data.get("memories"), list):
        summary = SectionSummary(name="JSON memories", known=True)
        for index, item in enumerate(data["memories"]):
            if not isinstance(item, dict):
                warnings.append(ParseWarning(code="json_item_skipped", message=f"JSON memory #{index + 1} was not an object."))
                continue
            try:
                memory = MemoryInput.model_validate(item)
            except ValidationError:
                warnings.append(ParseWarning(code="json_item_invalid", message=f"JSON memory #{index + 1} did not match the memory schema."))
                continue
            inferred = memory.source == Source.INFERRED
            confidence = memory.confidence if memory.confidence is not None else (0.55 if inferred else 0.85)
            cand = Candidate(
                key="pending",
                section="Imported JSON",
                section_known=True,
                kind=memory.kind,
                subject=memory.subject,
                statement=memory.statement,
                details=memory.details,
                tags=memory.tags,
                scope=memory.scope,
                sensitivity=memory.sensitivity,
                inferred=inferred,
                needs_review=False,
                default_checked=(memory.sensitivity == Sensitivity.NORMAL and not inferred),
                confidence=confidence,
                evidence=memory.evidence or memory.statement,
            )
            candidates.append(cand)
            summary.candidates += 1
            summary.bullets += 1
            if inferred:
                summary.inferred += 1
        summaries.append(summary)
        return candidates, summaries
    return None


def parse_snapshot(raw_markdown: str) -> ParseResult:
    """Parse a pasted memory snapshot. Never raises on untrusted input."""
    raw = (raw_markdown or "").replace("\r\n", "\n").replace("\r", "\n")
    sanitized, findings = redact(raw)
    counts = category_counts(findings)
    warnings: list[ParseWarning] = []
    json_result = _parse_json(sanitized, warnings)
    truncated = False
    if json_result is not None:
        candidates, summaries = json_result
    else:
        candidates, summaries, truncated = _parse_markdown(sanitized, warnings)
    for index, candidate in enumerate(candidates):
        candidate.key = f"cand_{index:03d}"
    summary = {
        "bullets": len(candidates),
        "default_checked": sum(1 for c in candidates if c.default_checked),
        "needs_review": sum(1 for c in candidates if not c.default_checked),
        "inferred": sum(1 for c in candidates if c.inferred),
        "secrets_redacted": sum(counts.values()),
    }
    return ParseResult(
        candidates=candidates,
        warnings=warnings,
        sanitized_markdown=sanitized,
        secret_counts=counts,
        sections=summaries,
        stats=summary,
    )
