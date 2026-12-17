"""Plain-text normalization and Markdown/HTML inline escaping."""

from __future__ import annotations

import re

_WS_RE = re.compile(r"\s+")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_MD_INLINE = "`*_[]|"


def flatten_inline(text: str, *, max_length: int | None = None) -> str:
    """Collapse all whitespace/control characters so a value stays on one line."""
    cleaned = _CONTROL_RE.sub(" ", text or "")
    cleaned = _WS_RE.sub(" ", cleaned).strip()
    if max_length is not None and len(cleaned) > max_length:
        return cleaned[: max(0, max_length - 1)].rstrip() + "…"
    return cleaned


def escape_inline(text: str, *, max_length: int | None = None) -> str:
    """Flatten then escape HTML-significant and Markdown inline control characters.

    Used for context pack content and metadata so a memory or purpose string can never
    open a heading, link, HTML tag or new list item. The UI also renders text as text.
    """
    flat = flatten_inline(text, max_length=max_length)
    out = flat.replace("\\", "\\\\")
    for char in _MD_INLINE:
        out = out.replace(char, "\\" + char)
    return out.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
