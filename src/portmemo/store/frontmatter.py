"""Strict Markdown + YAML front matter codec for snapshot documents.

Only identity/status fields belong in front matter; parsed sections are derived on read.
The loader rejects aliases, duplicate keys, unknown fields, non-string scalars and oversized
front matter. The raw body is preserved (LF-normalized).
"""

from __future__ import annotations

from typing import Any

import yaml

from portmemo.core.crypto import MAX_FRONTMATTER
from portmemo.core.models import SourceDocument
from portmemo.store.files import normalize_lf


class FrontmatterError(ValueError):
    """Invalid document front matter or body."""


class _StrictLoader(yaml.SafeLoader):
    def compose_node(self, parent: Any, index: Any) -> Any:
        if self.check_event(yaml.AliasEvent):
            raise FrontmatterError("YAML aliases are not allowed in front matter")
        return super().compose_node(parent, index)

    def construct_mapping(self, node: Any, deep: bool = False) -> dict[Any, Any]:
        if not isinstance(node, yaml.MappingNode):
            raise FrontmatterError("front matter must be a mapping")
        mapping: dict[Any, Any] = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in mapping:
                raise FrontmatterError(f"duplicate front matter field: {key}")
            mapping[key] = self.construct_object(value_node, deep=deep)
        return mapping


yaml.SafeLoader.add_constructor("tag:yaml.org,2002:timestamp", lambda loader, node: loader.construct_scalar(node))

_ALLOWED_FIELDS = ("schema_version", "id", "title", "assistant", "created", "updated", "status")
_FRONT_KEYS = ("schema_version", "id", "title", "assistant", "created", "updated", "status")


def _split(text: str) -> tuple[str, str]:
    normalized = normalize_lf(text)
    if not normalized.startswith("---\n"):
        raise FrontmatterError("document must start with a '---' front matter block")
    lines = normalized.split("\n")
    closing = None
    for index in range(1, len(lines)):
        if lines[index] == "---":
            closing = index
            break
    if closing is None:
        raise FrontmatterError("front matter block is not closed")
    front_text = "\n".join(lines[1:closing])
    if len(front_text.encode("utf-8")) > MAX_FRONTMATTER:
        raise FrontmatterError("front matter is too large")
    body = "\n".join(lines[closing + 1 :])
    return front_text, body


def parse_document(text: str) -> SourceDocument:
    front_text, body = _split(text)
    try:
        data = yaml.load(front_text, Loader=_StrictLoader)  # noqa: S506 - strict SafeLoader subclass
    except FrontmatterError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise FrontmatterError("could not parse document front matter") from exc
    if not isinstance(data, dict):
        raise FrontmatterError("front matter must be a mapping")
    unknown = set(data) - set(_ALLOWED_FIELDS)
    if unknown:
        raise FrontmatterError(f"unknown front matter field(s): {', '.join(sorted(map(str, unknown)))}")
    missing = set(_ALLOWED_FIELDS) - set(data)
    if missing:
        raise FrontmatterError(f"missing front matter field(s): {', '.join(sorted(missing))}")
    if data["schema_version"] != 1 or isinstance(data["schema_version"], bool):
        raise FrontmatterError("unsupported document schema_version")
    for key in _FRONT_KEYS:
        if key == "schema_version":
            continue
        if not isinstance(data[key], str):
            raise FrontmatterError(f"front matter field {key} must be a string")
    return SourceDocument(
        schema_version=1,
        id=data["id"],
        title=data["title"],
        assistant=data["assistant"],
        raw_markdown=body,
        created=data["created"],
        updated=data["updated"],
        status=data["status"],
    )


def dump_document(document: SourceDocument) -> str:
    meta = {
        "schema_version": 1,
        "id": document.id,
        "title": document.title,
        "assistant": document.assistant.value,
        "created": document.created,
        "updated": document.updated,
        "status": document.status.value,
    }
    front = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=1000)
    body = normalize_lf(document.raw_markdown)
    return f"---\n{front}---\n{body}"
