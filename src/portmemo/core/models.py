"""Durable domain models shared by core, store, application and API."""

from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from portmemo.core.escaping import flatten_inline
from portmemo.core.ids import is_valid_id, normalize_tags, validate_scope
from portmemo.version import SCHEMA_VERSION


class Kind(StrEnum):
    FACT = "fact"
    PREFERENCE = "preference"
    PERSON = "person"
    RELATIONSHIP = "relationship"
    PROJECT = "project"
    GOAL = "goal"
    ROUTINE = "routine"
    BOUNDARY = "boundary"
    STYLE = "style"
    DECISION = "decision"


class Sensitivity(StrEnum):
    NORMAL = "normal"
    SENSITIVE = "sensitive"
    PRIVATE = "private"


class Status(StrEnum):
    ACTIVE = "active"
    PROPOSED = "proposed"
    SUPERSEDED = "superseded"
    ARCHIVED = "archived"


class Source(StrEnum):
    ASSISTANT = "assistant"
    EXPORT = "export"
    MANUAL = "manual"
    INFERRED = "inferred"


class Assistant(StrEnum):
    CHATGPT = "chatgpt"
    OPENAI_DOTS = "openai-dots"
    CLAUDE = "claude"
    CLAUDE_DUET = "claude-duet"
    GEMINI = "gemini"
    GEMINI_MINIS = "gemini-minis"
    GROK_BOT = "grok-bot"
    META_MUSE = "meta-muse"
    COPILOT = "copilot"
    GENERIC = "generic"
    MANUAL = "manual"
    KIMI = "kimi"
    DOUBAO = "doubao"
    QWEN = "qwen"
    DEEPSEEK = "deepseek"
    YUANBAO = "yuanbao"
    WENXIN = "wenxin"
    ZHIPU = "zhipu"
    XINGHUO = "xinghuo"
    XIAOYI = "xiaoyi"
    MINIMAX = "minimax"
    GROK = "grok"
    PERPLEXITY = "perplexity"
    MISTRAL = "mistral"


class Destination(StrEnum):
    CHATGPT = "chatgpt"
    CLAUDE = "claude"
    GEMINI = "gemini"
    META_MUSE = "meta-muse"
    COPILOT = "copilot"
    GENERIC = "generic"
    DIGITALMATE = "digitalmate"
    JIUWENSWARM = "jiuwenswarm"


class PackType(StrEnum):
    WORK = "work"
    PERSONAL = "personal"


class BudgetMode(StrEnum):
    TOKENS = "tokens"
    CHARACTERS = "characters"


class DocumentStatus(StrEnum):
    ACTIVE = "active"
    ARCHIVED = "archived"


ASSISTANT_LABELS = {
    Assistant.CHATGPT: "ChatGPT",
    Assistant.OPENAI_DOTS: "OpenAI Dots",
    Assistant.CLAUDE: "Claude",
    Assistant.CLAUDE_DUET: "Claude Duet",
    Assistant.GEMINI: "Gemini",
    Assistant.GEMINI_MINIS: "Gemini Minis",
    Assistant.GROK_BOT: "Grok Bot",
    Assistant.META_MUSE: "Meta Muse",
    Assistant.COPILOT: "Copilot",
    Assistant.GENERIC: "Another assistant",
    Assistant.MANUAL: "Manual note",
}
ASSISTANT_LABELS.update(
    {
        Assistant.KIMI: "Kimi",
        Assistant.DOUBAO: "Doubao (豆包)",
        Assistant.QWEN: "Qwen (千问)",
        Assistant.DEEPSEEK: "DeepSeek",
        Assistant.YUANBAO: "Yuanbao (元宝)",
        Assistant.WENXIN: "Wenxin / Wenxiaoyan (文心/文小言)",
        Assistant.ZHIPU: "Zhipu Qingyan (智谱清言)",
        Assistant.XINGHUO: "iFlytek Spark (讯飞星火)",
        Assistant.XIAOYI: "Xiaoyi (小艺)",
        Assistant.MINIMAX: "MiniMax (海螺 AI)",
        Assistant.GROK: "Grok",
        Assistant.PERPLEXITY: "Perplexity",
        Assistant.MISTRAL: "Mistral Le Chat",
    }
)
DESTINATION_LABELS = {
    Destination.CHATGPT: "ChatGPT",
    Destination.CLAUDE: "Claude",
    Destination.GEMINI: "Gemini",
    Destination.META_MUSE: "Meta Muse",
    Destination.COPILOT: "Copilot",
    Destination.GENERIC: "Generic assistant / agent",
    Destination.DIGITALMATE: "DigitalMate",
    Destination.JIUWENSWARM: "jiuwenswarm",
}
SENSITIVITY_RANK = {Sensitivity.NORMAL: 0, Sensitivity.SENSITIVE: 1, Sensitivity.PRIVATE: 2}


def _normalize_statement(value: str) -> str:
    cleaned = flatten_inline(value)
    if not cleaned:
        raise ValueError("statement must not be empty")
    if len(cleaned) > 600:
        raise ValueError("statement must be at most 600 characters")
    return cleaned


def _normalize_subject(value: str) -> str:
    cleaned = flatten_inline(value)
    if not cleaned:
        raise ValueError("subject must not be empty")
    if len(cleaned) > 120:
        raise ValueError("subject must be at most 120 characters")
    return cleaned


def _normalize_details(value: str) -> str:
    cleaned = (value or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if len(cleaned) > 8000:
        raise ValueError("details must be at most 8000 characters")
    return cleaned


def _normalize_evidence(value: str) -> str:
    cleaned = (value or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if len(cleaned) > 4000:
        raise ValueError("evidence must be at most 4000 characters")
    return cleaned


def _normalize_expires(value: str | None) -> str | None:
    if value is None:
        return None
    import re

    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("expires_at must be YYYY-MM-DD or null")
    return value


def _clean_tags(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        value = [part for part in value.replace(",", " ").split() if part]
    if not isinstance(value, (list, tuple)):
        raise ValueError("tags must be a list of strings")
    normalized = normalize_tags(list(value))
    if len(normalized) > 20:
        raise ValueError("at most 20 tags are allowed")
    return normalized


class MemoryRecord(BaseModel):
    """One curated memory. This is also the exact JSON shape stored on disk."""

    model_config = ConfigDict(extra="forbid")

    schema_version: int = SCHEMA_VERSION
    id: str
    kind: Kind
    subject: str
    statement: str
    details: str = ""
    tags: list[str] = Field(default_factory=list)
    scope: str
    sensitivity: Sensitivity = Sensitivity.NORMAL
    status: Status = Status.ACTIVE
    source: Source = Source.MANUAL
    evidence: str = ""
    confidence: float = Field(default=0.9, ge=0.0, le=1.0)
    created: str
    updated: str
    last_confirmed: str
    expires_at: str | None = None
    supersedes: list[str] = Field(default_factory=list)
    superseded_by: str | None = None
    document_id: str | None = None
    section: str | None = None

    @field_validator("id")
    @classmethod
    def _id(cls, value: str) -> str:
        if not is_valid_id(value, "mem"):
            raise ValueError("id must be mem_<hex>")
        return value

    @field_validator("schema_version")
    @classmethod
    def _schema(cls, value: int) -> int:
        if value != SCHEMA_VERSION:
            raise ValueError(f"unsupported record schema_version: {value}")
        return value

    @field_validator("subject")
    @classmethod
    def _subject(cls, value: str) -> str:
        return _normalize_subject(value)

    @field_validator("statement")
    @classmethod
    def _statement(cls, value: str) -> str:
        return _normalize_statement(value)

    @field_validator("details")
    @classmethod
    def _details(cls, value: str) -> str:
        return _normalize_details(value)

    @field_validator("evidence")
    @classmethod
    def _evidence(cls, value: str) -> str:
        return _normalize_evidence(value)

    @field_validator("tags", mode="before")
    @classmethod
    def _tags(cls, value: Any) -> list[str]:
        return _clean_tags(value)

    @field_validator("scope")
    @classmethod
    def _scope(cls, value: str) -> str:
        return validate_scope(value)

    @field_validator("document_id")
    @classmethod
    def _doc(cls, value: str | None) -> str | None:
        if value is not None and not is_valid_id(value, "doc"):
            raise ValueError("document_id must be doc_<hex> or null")
        return value

    @field_validator("superseded_by")
    @classmethod
    def _superseded_by(cls, value: str | None) -> str | None:
        if value is not None and not is_valid_id(value, "mem"):
            raise ValueError("superseded_by must be mem_<hex> or null")
        return value

    @field_validator("supersedes")
    @classmethod
    def _supersedes(cls, value: list[str]) -> list[str]:
        for item in value:
            if not is_valid_id(item, "mem"):
                raise ValueError("supersedes entries must be mem_<hex>")
        return list(dict.fromkeys(value))

    @field_validator("section")
    @classmethod
    def _section(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = flatten_inline(value)
        if not cleaned or len(cleaned) > 120:
            raise ValueError("section must be 1-120 characters or null")
        return cleaned

    @field_validator("expires_at")
    @classmethod
    def _expires(cls, value: str | None) -> str | None:
        return _normalize_expires(value)

    @model_validator(mode="after")
    def _document_section_pair(self) -> MemoryRecord:
        return self


class MemoryInput(BaseModel):
    """Fields a human or import review supplies for a new manual memory."""

    model_config = ConfigDict(extra="forbid")

    kind: Kind
    subject: str
    statement: str
    details: str = ""
    tags: list[str] = Field(default_factory=list)
    scope: str
    sensitivity: Sensitivity = Sensitivity.NORMAL
    source: Source = Source.MANUAL
    evidence: str = ""
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    expires_at: str | None = None

    @field_validator("subject")
    @classmethod
    def _subject(cls, value: str) -> str:
        return _normalize_subject(value)

    @field_validator("statement")
    @classmethod
    def _statement(cls, value: str) -> str:
        return _normalize_statement(value)

    @field_validator("details")
    @classmethod
    def _details(cls, value: str) -> str:
        return _normalize_details(value)

    @field_validator("evidence")
    @classmethod
    def _evidence(cls, value: str) -> str:
        return _normalize_evidence(value)

    @field_validator("tags", mode="before")
    @classmethod
    def _tags(cls, value: Any) -> list[str]:
        return _clean_tags(value)

    @field_validator("scope")
    @classmethod
    def _scope(cls, value: str) -> str:
        return validate_scope(value)

    @field_validator("expires_at")
    @classmethod
    def _expires(cls, value: str | None) -> str | None:
        return _normalize_expires(value)


class SourceDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: int = SCHEMA_VERSION
    id: str
    title: str
    assistant: Assistant
    raw_markdown: str
    created: str
    updated: str
    status: DocumentStatus = DocumentStatus.ACTIVE

    @field_validator("id")
    @classmethod
    def _id(cls, value: str) -> str:
        if not is_valid_id(value, "doc"):
            raise ValueError("id must be doc_<hex>")
        return value

    @field_validator("title")
    @classmethod
    def _title(cls, value: str) -> str:
        cleaned = flatten_inline(value)
        if not cleaned or len(cleaned) > 160:
            raise ValueError("title must be 1-160 characters")
        return cleaned

    @field_validator("raw_markdown")
    @classmethod
    def _raw(cls, value: str) -> str:
        normalized = (value or "").replace("\r\n", "\n").replace("\r", "\n")
        if len(normalized) > 200_000:
            raise ValueError("snapshot is too large (200000 character limit)")
        return normalized


class Profile(BaseModel):
    schema_version: int = SCHEMA_VERSION
    initialized: bool = False
    demo: bool = False
    created_at: str | None = None
    first_memory_at: str | None = None
    first_pack_at: str | None = None


class TokenCreate(BaseModel):
    """Create a read-only MCP token bound to one built transfer session."""

    model_config = ConfigDict(extra="forbid")

    label: str = Field(min_length=1, max_length=60)
    transfer_id: str
    allow_sensitive: bool = False

    @field_validator("label")
    @classmethod
    def _label(cls, value: str) -> str:
        cleaned = flatten_inline(value)
        if not cleaned:
            raise ValueError("label must not be empty")
        return cleaned[:60]

    @field_validator("transfer_id")
    @classmethod
    def _transfer(cls, value: str) -> str:
        if not is_valid_id(value, "tr"):
            raise ValueError("transfer_id must be tr_<hex>")
        return value


class TokenRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    prefix: str
    token_hash: str
    transfer_id: str
    allow_sensitive: bool = False
    created_at: str
    last_used_at: str | None = None
    revoked_at: str | None = None

    @field_validator("id")
    @classmethod
    def _id(cls, value: str) -> str:
        if not is_valid_id(value, "tok"):
            raise ValueError("id must be tok_<hex>")
        return value

    @property
    def active(self) -> bool:
        return self.revoked_at is None


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    kind: Literal["memory", "forget"]
    status: Literal["pending", "approved", "rejected"] = "pending"
    payload: dict[str, Any]
    payload_hash: str
    rationale: str = ""
    token_id: str
    created_at: str
    decided_at: str | None = None
    decided_by: str | None = None
    result_record_id: str | None = None

    @field_validator("id")
    @classmethod
    def _id(cls, value: str) -> str:
        if not is_valid_id(value, "prop"):
            raise ValueError("id must be prop_<hex>")
        return value


class AuditEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    seq: int
    at: str
    type: str
    actor: str
    data: dict[str, Any] = Field(default_factory=dict)
    prev_hash: str
    hash: str


class Tombstone(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_id: str
    at: str

    @field_validator("record_id")
    @classmethod
    def _id(cls, value: str) -> str:
        if not is_valid_id(value, "mem"):
            raise ValueError("record_id must be mem_<hex>")
        return value


class AISettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool = False
    base_url: str = ""
    model: str = ""


class AppSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: int = SCHEMA_VERSION
    ai: AISettings = Field(default_factory=AISettings)


class TransferStatus(StrEnum):
    DRAFT = "draft"
    BUILT = "built"


class SavedPack(BaseModel):
    """Immutable handoff pack generated from one transfer session."""

    model_config = ConfigDict(extra="forbid")

    schema_version: int = SCHEMA_VERSION
    id: str
    destination: Destination
    purpose: str
    pack_type: PackType
    budget_mode: BudgetMode
    budget_value: int
    allow_sensitive: bool = False
    allow_private: bool = False
    selected_record_ids: list[str] = Field(default_factory=list)
    auto_record_ids: list[str] = Field(default_factory=list)
    manual_record_ids: list[str] = Field(default_factory=list)
    excluded_ids: list[str] = Field(default_factory=list)
    content: str
    content_hash: str
    estimated_tokens: int
    character_count: int
    generated_at: str
    source: Literal["web", "cli", "mcp"] = "web"
    pack_format: str = "portmemo-pack/1"

    @field_validator("id")
    @classmethod
    def _id(cls, value: str) -> str:
        if not is_valid_id(value, "pack"):
            raise ValueError("id must be pack_<hex>")
        return value


class Transfer(BaseModel):
    """One transfer session: pasted snapshot + reviewed items + generated handoff packs.

    This is a working copy, not a memory vault. Deleting the transfer removes the snapshot,
    items, handoff packs and revokes any MCP tokens bound to it.
    """

    model_config = ConfigDict(extra="forbid")

    schema_version: int = SCHEMA_VERSION
    id: str
    title: str
    source_assistant: Assistant
    raw_markdown: str
    status: TransferStatus = TransferStatus.BUILT
    items: list[MemoryRecord] = Field(default_factory=list)
    packs: list[SavedPack] = Field(default_factory=list)
    created_at: str
    updated_at: str
    built_at: str | None = None
    demo: bool = False

    @field_validator("id")
    @classmethod
    def _id(cls, value: str) -> str:
        if not is_valid_id(value, "tr"):
            raise ValueError("id must be tr_<hex>")
        return value

    @field_validator("title")
    @classmethod
    def _title(cls, value: str) -> str:
        cleaned = flatten_inline(value)
        if not cleaned or len(cleaned) > 160:
            raise ValueError("title must be 1-160 characters")
        return cleaned

    @field_validator("raw_markdown")
    @classmethod
    def _raw(cls, value: str) -> str:
        normalized = (value or "").replace("\r\n", "\n").replace("\r", "\n")
        if len(normalized) > 200_000:
            raise ValueError("snapshot is too large (200000 character limit)")
        return normalized
