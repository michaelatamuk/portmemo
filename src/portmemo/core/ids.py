"""Validated identifiers, scopes, and tag normalization."""

from __future__ import annotations

import re
import secrets

ID_PREFIXES = ("mem", "doc", "pack", "prop", "tok", "cand", "tr")
_ID_RE = re.compile(r"^(mem|doc|pack|prop|tok|cand|tr)_[a-z0-9]{8,40}$")
_ID_ANY_RE = re.compile(r"^[a-z]+_[a-z0-9]{8,40}$")
_SCOPE_RE = re.compile(r"^(work|personal|project:[a-z0-9][a-z0-9_-]{0,39})$")
_TAG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
PROJECT_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")


def new_id(prefix: str) -> str:
    if prefix not in ID_PREFIXES:
        raise ValueError(f"unknown id prefix: {prefix}")
    return f"{prefix}_{secrets.token_hex(6)}"


def is_valid_id(value: object, prefix: str | None = None) -> bool:
    if not isinstance(value, str) or not _ID_RE.match(value):
        return False
    return prefix is None or value.startswith(f"{prefix}_")


def validate_id(value: str, prefix: str | None = None) -> str:
    if not is_valid_id(value, prefix):
        expected = f"{prefix}_" if prefix else "mem_/doc_/pack_/prop_/tok_"
        raise ValueError(f"invalid identifier (expected {expected}<hex>)")
    return value


def is_valid_scope(value: object) -> bool:
    return isinstance(value, str) and bool(_SCOPE_RE.match(value))


def validate_scope(value: str) -> str:
    value = value.strip().lower()
    if not _SCOPE_RE.match(value):
        raise ValueError("scope must be work, personal, or project:<slug>")
    return value


def project_slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return slug[:40] or "project"


def normalize_tag(tag: str) -> str:
    cleaned = re.sub(r"[^a-z0-9_-]+", "-", tag.strip().lower()).strip("-_")
    return cleaned[:32]


def normalize_tags(tags: list[str] | tuple[str, ...] | None) -> list[str]:
    if not tags:
        return []
    out: list[str] = []
    for raw in tags:
        tag = normalize_tag(str(raw))
        if tag and _TAG_RE.match(tag) and tag not in out:
            out.append(tag)
    return out[:20]


def scope_label(scope: str) -> str:
    if scope == "work":
        return "Work"
    if scope == "personal":
        return "Personal"
    return f"Project: {scope.split(':', 1)[1]}"
